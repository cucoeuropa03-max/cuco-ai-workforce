"""Knowledge facade — the single entry point the API controllers call.

It wires the WeKnora client, the scope matrix, the search pipeline and the
publication flow together. Controllers never reach WeKnora or the database
directly; everything flows through this service and its collaborators.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.factory import get_weknora_client
from app.models.enums import KnowledgeQueryStatus
from app.models.knowledge_access_scope import KnowledgeAccessScope
from app.repositories.knowledge_query import (
    KnowledgeQueryRepository,
    SQLAlchemyKnowledgeQueryRepository,
)
from app.repositories.knowledge_scope import (
    KnowledgeScopeRepository,
    SQLAlchemyKnowledgeScopeRepository,
)
from app.schemas.knowledge import (
    AgentKnowledgeScopeRead,
    CaseKnowledgeResponse,
    ChangeProposalRequest,
    ChangeProposalResponse,
    KnowledgeQueryListResponse,
    KnowledgeQueryRead,
)
from app.schemas.knowledge_publication import (
    KnowledgePublicationCreate,
    KnowledgePublicationRead,
)
from app.schemas.knowledge_reference import KnowledgeReferenceRead
from app.schemas.knowledge_search import KnowledgeSearchRequest, KnowledgeSearchResult
from app.schemas.weknora import WeKnoraHealthResponse, WeKnoraKnowledgeBaseRead
from app.services.agent import AgentService
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.knowledge_access_service import KnowledgeAccessService
from app.services.knowledge_publication_service import KnowledgePublicationService
from app.services.knowledge_reference_service import KnowledgeReferenceService
from app.services.knowledge_search_service import KnowledgeSearchService
from app.services.knowledge_sync_service import KnowledgeSyncService


class KnowledgeService:
    def __init__(
        self,
        client: WeKnoraClient | None = None,
        search_service: KnowledgeSearchService | None = None,
        publication_service: KnowledgePublicationService | None = None,
        reference_service: KnowledgeReferenceService | None = None,
        query_repo: KnowledgeQueryRepository | None = None,
        scope_repo: KnowledgeScopeRepository | None = None,
        access_service: KnowledgeAccessService | None = None,
        agent_service: AgentService | None = None,
        case_service: CaseService | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._client = client or get_weknora_client()
        self._access = access_service or KnowledgeAccessService()
        self._search = search_service or KnowledgeSearchService(client=self._client)
        self._publication = publication_service or KnowledgePublicationService(
            client=self._client
        )
        self._references = reference_service or KnowledgeReferenceService()
        self._query_repo = query_repo or SQLAlchemyKnowledgeQueryRepository()
        self._scope_repo = scope_repo or SQLAlchemyKnowledgeScopeRepository()
        self._agents = agent_service or AgentService()
        self._cases = case_service or CaseService()
        self._audit = audit_service or AuditService()
        self._sync = KnowledgeSyncService(self._client, self._access)

    # ---- WeKnora integration surface ------------------------------------

    def health(self, db: Session) -> WeKnoraHealthResponse:
        status = self._client.health_check()
        self._audit.record(
            db,
            entity_type="weknora",
            entity_id=0,
            action="WEKNORA_HEALTH_CHECKED",
            after={"mode": status.mode, "available": status.available},
            performed_by="system",
        )
        db.commit()
        return WeKnoraHealthResponse(
            mode=status.mode,
            available=status.available,
            healthy=status.healthy,
            latency_ms=status.latency_ms,
            message=status.message,
            workspace_configured=bool(settings.WEKNORA_WORKSPACE_ID),
            write_enabled=settings.WEKNORA_ENABLE_WRITE,
        )

    def list_knowledge_bases(self) -> list[WeKnoraKnowledgeBaseRead]:
        bases = self._client.list_knowledge_bases()
        return [WeKnoraKnowledgeBaseRead(**kb.model_dump()) for kb in bases]

    def integration_mode(self) -> str:
        return self._sync.mode()

    def mapping_status(self) -> dict:
        return self._sync.mapping_status()

    def list_collections(self) -> list[dict]:
        """Return the logical knowledge scope matrix with configuration status."""
        result = []
        for col in self._access.collections():
            external = (
                col.get("external_workspace_id"),
                col.get("external_knowledge_base_id"),
            )
            configured = all(v and v != "REQUIRES_CONFIGURATION" for v in external)
            result.append(
                {
                    "local_scope_code": col.get("local_scope_code"),
                    "display_name": col.get("display_name"),
                    "external_workspace_id": col.get("external_workspace_id"),
                    "external_knowledge_base_id": col.get("external_knowledge_base_id"),
                    "allowed_agents": col.get("allowed_agents") or [],
                    "allowed_case_types": col.get("allowed_case_types") or [],
                    "allowed_platforms": col.get("allowed_platforms") or [],
                    "allowed_languages": col.get("allowed_languages") or [],
                    "minimum_status": col.get("minimum_status"),
                    "searchable": bool(col.get("searchable", True)),
                    "writable": bool(col.get("writable", False)),
                    "requires_approval": bool(col.get("requires_approval", True)),
                    "description": col.get("description"),
                    "configured": configured,
                }
            )
        return result

    # ---- search & references --------------------------------------------

    def search(self, db: Session, req: KnowledgeSearchRequest) -> KnowledgeSearchResult:
        return self._search.search(db, req)

    def list_queries(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        case_id: int | None = None,
        agent_id: int | None = None,
        status: KnowledgeQueryStatus | None = None,
    ) -> KnowledgeQueryListResponse:
        items, total = self._query_repo.list(
            db,
            skip=skip,
            limit=limit,
            case_id=case_id,
            agent_id=agent_id,
            status=status,
        )
        return KnowledgeQueryListResponse(
            items=[KnowledgeQueryRead.model_validate(q) for q in items], total=total
        )

    def get_query(self, db: Session, query_id: int) -> KnowledgeQueryRead:
        query = self._query_repo.get(db, query_id)
        if query is None:
            from app.services.errors import NotFoundError

            raise NotFoundError("KnowledgeQuery", query_id)
        return KnowledgeQueryRead.model_validate(query)

    def get_reference(self, db: Session, reference_id: int) -> KnowledgeReferenceRead:
        ref = self._references.get(db, reference_id)
        return KnowledgeReferenceRead.model_validate(ref)

    def case_knowledge(self, db: Session, case_id: int) -> CaseKnowledgeResponse:
        self._cases.get(db, case_id)  # 404 if missing
        queries, _ = self._query_repo.list(db, case_id=case_id, skip=0, limit=200)
        references = self._references.list_by_case(db, case_id)
        return CaseKnowledgeResponse(
            queries=[KnowledgeQueryRead.model_validate(q) for q in queries],
            references=[KnowledgeReferenceRead.model_validate(r) for r in references],
            service_status=self.health(db),
        )

    # ---- agent scopes ----------------------------------------------------

    def agent_scopes(self, db: Session, agent_id: int) -> list[AgentKnowledgeScopeRead]:
        agent = self._agents.get(db, agent_id)
        persisted = self._scope_repo.list_by_agent(db, agent_id)
        if not persisted:
            self._sync_scopes(db, agent_id, agent.employee_code)
            persisted = self._scope_repo.list_by_agent(db, agent_id)

        by_code = {s.scope_code: s for s in persisted}
        result: list[AgentKnowledgeScopeRead] = []
        for code in self._access.scope_codes():
            scope = by_code.get(code)
            col = self._access.collection(code)
            if scope is not None:
                result.append(
                    AgentKnowledgeScopeRead(
                        scope_code=code,
                        display_name=(col or {}).get("display_name"),
                        can_search=scope.can_search,
                        can_view_source=scope.can_view_source,
                        can_propose_change=scope.can_propose_change,
                        can_publish=scope.can_publish,
                        source="persisted",
                    )
                )
            else:
                perms = next(
                    (p for p in self._access.scope_permissions_for_agent(agent.employee_code)
                     if p["scope_code"] == code),
                    None,
                )
                result.append(
                    AgentKnowledgeScopeRead(
                        scope_code=code,
                        display_name=(col or {}).get("display_name"),
                        can_search=(perms or {}).get("can_search", False),
                        can_view_source=(perms or {}).get("can_view_source", False),
                        can_propose_change=(perms or {}).get("can_propose_change", False),
                        can_publish=False,
                    )
                )
        return result

    # ---- publication -----------------------------------------------------

    def create_change_proposal(
        self, db: Session, req: ChangeProposalRequest
    ) -> ChangeProposalResponse:
        approval, publication = self._publication.create_change_proposal(db, req)
        return ChangeProposalResponse(
            approval=approval, publication=publication
        )

    def publish(self, db: Session, data: KnowledgePublicationCreate) -> KnowledgePublicationRead:
        publication = self._publication.publish(db, data)
        return KnowledgePublicationRead.model_validate(publication)

    def get_publication(self, db: Session, publication_id: int) -> KnowledgePublicationRead:
        publication = self._publication.get(db, publication_id)
        return KnowledgePublicationRead.model_validate(publication)

    def get_publication_by_approval(
        self, db: Session, approval_id: int
    ) -> KnowledgePublicationRead | None:
        publication = self._publication.get_by_approval(db, approval_id)
        if publication is None:
            return None
        return KnowledgePublicationRead.model_validate(publication)

    def retry_publication(
        self, db: Session, publication_id: int, actor_type: str, published_by: str | None
    ) -> KnowledgePublicationRead:
        publication = self._publication.retry(
            db, publication_id, actor_type, published_by
        )
        return KnowledgePublicationRead.model_validate(publication)

    # ---- internals -------------------------------------------------------

    def _sync_scopes(self, db: Session, agent_id: int, agent_code: str) -> None:
        for perm in self._access.scope_permissions_for_agent(agent_code):
            self._scope_repo.upsert(
                db,
                KnowledgeAccessScope(
                    agent_id=agent_id,
                    scope_code=perm["scope_code"],
                    can_search=perm["can_search"],
                    can_view_source=perm["can_view_source"],
                    can_propose_change=perm["can_propose_change"],
                    can_publish=False,
                ),
            )
        db.commit()
