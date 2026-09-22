"""Knowledge search — the Case → Agent → Scope → WeKnora → Snapshot pipeline.

This service enforces scope and approval-status rules and degrades safely:
NO_RELIABLE_KNOWLEDGE when nothing approved is found, KNOWLEDGE_CONFLICT when
sources disagree, and KNOWLEDGE_SERVICE_UNAVAILABLE when WeKnora is down.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.exceptions import WeKnoraError, WeKnoraUnavailableError
from app.integrations.weknora.factory import get_weknora_client
from app.integrations.weknora.models import SearchRequest
from app.models.enums import CaseType, KnowledgeQueryStatus, KnowledgeStatus
from app.models.knowledge_query import KnowledgeQuery
from app.repositories.knowledge_query import (
    KnowledgeQueryRepository,
    SQLAlchemyKnowledgeQueryRepository,
)
from app.schemas.knowledge_search import (
    KnowledgeHitRead,
    KnowledgeSearchRequest,
    KnowledgeSearchResult,
)
from app.services.agent import AgentService
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.errors import KnowledgeAccessDeniedError, NotFoundError
from app.services.knowledge_access_service import KnowledgeAccessService
from app.services.knowledge_reference_service import KnowledgeReferenceService


def _coerce_case_type(raw: str | None) -> CaseType | None:
    if not raw:
        return None
    try:
        return CaseType(raw)
    except ValueError:
        return None


class KnowledgeSearchService:
    def __init__(
        self,
        client: WeKnoraClient | None = None,
        access_service: KnowledgeAccessService | None = None,
        reference_service: KnowledgeReferenceService | None = None,
        audit_service: AuditService | None = None,
        query_repo: KnowledgeQueryRepository | None = None,
        agent_service: AgentService | None = None,
        case_service: CaseService | None = None,
    ) -> None:
        self._client = client or get_weknora_client()
        self._access = access_service or KnowledgeAccessService()
        self._references = reference_service or KnowledgeReferenceService()
        self._audit = audit_service or AuditService()
        self._query_repo = query_repo or SQLAlchemyKnowledgeQueryRepository()
        self._agents = agent_service or AgentService()
        self._cases = case_service or CaseService()

    def search(self, db: Session, req: KnowledgeSearchRequest) -> KnowledgeSearchResult:
        started = time.monotonic()

        agent = self._agents.get(db, req.agent_id) if req.agent_id is not None else None
        if agent is None:
            raise NotFoundError("Agent", req.agent_id or -1)

        case = self._cases.get(db, req.case_id) if req.case_id is not None else None

        # Permission: the agent must hold KNOWLEDGE_VIEW.
        perms = {p.permission_code for p in (agent.permissions or [])}
        if "KNOWLEDGE_VIEW" not in perms:
            self._audit.record(
                db,
                entity_type="employee",
                entity_id=agent.id,
                action="KNOWLEDGE_ACCESS_DENIED",
                after={"reason": "missing KNOWLEDGE_VIEW permission"},
                performed_by=agent.employee_code,
            )
            db.commit()
            raise KnowledgeAccessDeniedError(
                f"Agent {agent.employee_code} lacks KNOWLEDGE_VIEW permission"
            )

        case_type_str = case.case_type.value if case else (req.case_type or None)
        platform = case.platform if (case and case.platform) else req.platform
        applied = self._access.resolve_applied_scopes(
            agent_code=agent.employee_code,
            case_type=case_type_str,
            platform=platform,
            requested_scopes=req.allowed_scopes or None,
        )

        language = req.language or settings.WEKNORA_DEFAULT_LANGUAGE
        query = KnowledgeQuery(
            case_id=req.case_id,
            agent_id=req.agent_id,
            search_text=req.original_question,
            platform=platform,
            case_type=case.case_type if case else _coerce_case_type(req.case_type),
            language=language,
            requested_scopes=req.allowed_scopes or None,
            applied_scopes=applied,
            status=KnowledgeQueryStatus.SUCCESS,
            result_count=0,
        )
        query = self._query_repo.create(db, query)

        kb_ids = [
            col["external_knowledge_base_id"]
            for s in applied
            if (col := self._access.collection(s)) is not None
        ]
        client_req = SearchRequest(
            query=req.original_question,
            knowledge_base_ids=kb_ids,
            workspace_id=settings.WEKNORA_WORKSPACE_ID or None,
            max_results=req.max_results,
            include_sources=req.include_sources,
            platform=platform,
            case_type=case_type_str,
            language=language,
        )

        try:
            response = self._client.search_knowledge(client_req)
        except WeKnoraUnavailableError as exc:
            latency_ms = int((time.monotonic() - started) * 1000)
            query.status = KnowledgeQueryStatus.KNOWLEDGE_SERVICE_UNAVAILABLE
            query.error_code = "WEKNORA_UNAVAILABLE"
            query.latency_ms = latency_ms
            self._query_repo.update(db, query)
            self._audit.record(
                db,
                entity_type="knowledge_query",
                entity_id=query.id,
                action="KNOWLEDGE_SERVICE_FAILED",
                after={"error_code": "WEKNORA_UNAVAILABLE"},
                performed_by=agent.employee_code,
            )
            db.commit()
            return KnowledgeSearchResult(
                status=KnowledgeQueryStatus.KNOWLEDGE_SERVICE_UNAVAILABLE,
                message="WeKnora is unavailable; no result was fabricated.",
                query_id=query.id,
                query_number=query.query_number,
                applied_scopes=applied,
                latency_ms=latency_ms,
            )
        except WeKnoraError as exc:
            latency_ms = int((time.monotonic() - started) * 1000)
            query.status = KnowledgeQueryStatus.ERROR
            query.error_code = "WEKNORA_ERROR"
            query.latency_ms = latency_ms
            self._query_repo.update(db, query)
            self._audit.record(
                db,
                entity_type="knowledge_query",
                entity_id=query.id,
                action="KNOWLEDGE_SERVICE_FAILED",
                after={"error_code": "WEKNORA_ERROR"},
                performed_by=agent.employee_code,
            )
            db.commit()
            return KnowledgeSearchResult(
                status=KnowledgeQueryStatus.ERROR,
                message=str(exc),
                query_id=query.id,
                query_number=query.query_number,
                applied_scopes=applied,
                latency_ms=latency_ms,
            )

        allowed_set = set(applied)
        in_scope = [h for h in response.hits if h.scope_code in allowed_set]
        approved = [h for h in in_scope if h.status == KnowledgeStatus.APPROVED]

        # De-duplicate identical (id + version + content) hits.
        seen: set[tuple] = set()
        deduped = []
        for h in approved:
            key = (h.external_knowledge_id, h.version, h.content_hash)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(h)

        conflict = any(h.conflicting for h in deduped)

        references = [
            self._references.snapshot(
                db,
                case_id=req.case_id,
                agent_id=req.agent_id,
                query_id=query.id,
                hit=h,
            )
            for h in deduped
        ]
        for ref in references:
            self._audit.record(
                db,
                entity_type="knowledge_reference",
                entity_id=ref.id,
                action="KNOWLEDGE_REFERENCE_ATTACHED",
                after={"external_knowledge_id": ref.external_knowledge_id, "content_hash": ref.content_hash},
                performed_by=agent.employee_code,
            )

        latency_ms = int((time.monotonic() - started) * 1000)
        if conflict:
            final_status = KnowledgeQueryStatus.KNOWLEDGE_CONFLICT
            message = "Multiple sources conflict; escalation required."
        elif not deduped:
            final_status = KnowledgeQueryStatus.NO_RELIABLE_KNOWLEDGE
            message = "No approved knowledge found for this query."
        else:
            final_status = KnowledgeQueryStatus.SUCCESS
            message = None

        query.status = final_status
        query.result_count = len(deduped)
        query.latency_ms = latency_ms
        self._query_repo.update(db, query)

        self._audit.record(
            db,
            entity_type="knowledge_query",
            entity_id=query.id,
            action="KNOWLEDGE_SEARCHED",
            before={"search_text": req.original_question, "applied_scopes": applied},
            after={"status": final_status.value, "result_count": len(deduped)},
            performed_by=agent.employee_code,
        )
        if final_status == KnowledgeQueryStatus.NO_RELIABLE_KNOWLEDGE:
            self._audit.record(
                db,
                entity_type="knowledge_query",
                entity_id=query.id,
                action="KNOWLEDGE_NOT_FOUND",
                after={"applied_scopes": applied},
                performed_by=agent.employee_code,
            )
        elif final_status == KnowledgeQueryStatus.KNOWLEDGE_CONFLICT:
            self._audit.record(
                db,
                entity_type="knowledge_query",
                entity_id=query.id,
                action="KNOWLEDGE_CONFLICT_DETECTED",
                after={"conflicting_sources": [h.external_knowledge_id for h in deduped]},
                performed_by=agent.employee_code,
            )
        else:
            self._audit.record(
                db,
                entity_type="knowledge_query",
                entity_id=query.id,
                action="KNOWLEDGE_RESULT_RETURNED",
                after={"result_count": len(deduped)},
                performed_by=agent.employee_code,
            )
        db.commit()
        db.refresh(query)

        hit_reads = [
            KnowledgeHitRead(
                external_knowledge_id=h.external_knowledge_id,
                external_knowledge_base_id=h.external_knowledge_base_id,
                title=h.title,
                scope_code=h.scope_code,
                version=h.version,
                status=h.status,
                source_url=h.source_url,
                source_type=h.source_type,
                quoted_text=h.quoted_text,
                relevance_score=h.relevance_score,
                conflicting=h.conflicting,
            )
            for h in deduped
        ]

        return KnowledgeSearchResult(
            status=final_status,
            message=message,
            query_id=query.id,
            query_number=query.query_number,
            applied_scopes=applied,
            hits=hit_reads,
            references=references,
            latency_ms=latency_ms,
        )
