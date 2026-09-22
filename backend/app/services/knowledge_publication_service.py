"""Knowledge publication — the human-gated, controlled write to WeKnora.

Publication is strictly separated from approval. A knowledge change first
becomes a KNOWLEDGE_APPROVAL (draft). Only after a human APPROVES it — and only
when writes are enabled — may this service call the WeKnora write API. Agents
can never publish; every missing condition raises a governance violation.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.exceptions import WeKnoraError
from app.integrations.weknora.factory import get_weknora_client
from app.integrations.weknora.models import DraftRequest, PublishRequest
from app.models.approval import Approval
from app.models.enums import (
    ApprovalStatus,
    ApprovalType,
    KnowledgeOperationType,
    KnowledgePublicationStatus,
)
from app.models.knowledge_publication import KnowledgePublication
from app.repositories.approval import ApprovalRepository, SQLAlchemyApprovalRepository
from app.repositories.knowledge_publication import (
    KnowledgePublicationRepository,
    SQLAlchemyKnowledgePublicationRepository,
)
from app.schemas.approval import ApprovalCreate
from app.schemas.knowledge import ChangeProposalRequest
from app.schemas.knowledge_publication import KnowledgePublicationCreate
from app.services.agent import AgentService
from app.services.approval import ApprovalService
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.knowledge_access_service import KnowledgeAccessService


def _payload_hash(
    scope_code: str,
    operation_type: KnowledgeOperationType,
    title: str,
    new_content: str | None,
) -> str:
    op = operation_type.value if isinstance(operation_type, KnowledgeOperationType) else str(operation_type)
    canonical = json.dumps(
        {
            "target_scope_code": scope_code,
            "operation_type": op,
            "title": title,
            "new_content": new_content or "",
        },
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class KnowledgePublicationService:
    def __init__(
        self,
        client: WeKnoraClient | None = None,
        approval_service: ApprovalService | None = None,
        agent_service: AgentService | None = None,
        publication_repo: KnowledgePublicationRepository | None = None,
        audit_service: AuditService | None = None,
        access_service: KnowledgeAccessService | None = None,
    ) -> None:
        self._client = client or get_weknora_client()
        self._approvals = approval_service or ApprovalService()
        self._agents = agent_service or AgentService()
        self._pub_repo = publication_repo or SQLAlchemyKnowledgePublicationRepository()
        self._audit = audit_service or AuditService()
        self._access = access_service or KnowledgeAccessService()

    # ---- change proposal -------------------------------------------------

    def create_change_proposal(
        self, db: Session, req: ChangeProposalRequest
    ) -> tuple[Approval, KnowledgePublication]:
        agent_code: str | None = None
        if req.agent_id is not None:
            agent_code = self._agents.get(db, req.agent_id).employee_code

        digest = _payload_hash(
            req.target_scope_code, req.operation_type, req.title, req.new_content
        )
        lesson_reference = req.lesson_reference or "CHANGE-PROPOSAL"

        approval = self._approvals.create(
            db,
            ApprovalCreate(
                approval_type=ApprovalType.KNOWLEDGE_APPROVAL,
                title=req.title,
                summary=req.change_summary,
                case_id=req.case_id,
                created_by=req.created_by,
                created_by_agent=agent_code,
                risk_level=req.risk_level,
                payload={
                    "lesson_reference": lesson_reference,
                    "affected_knowledge": req.change_summary,
                    "change_summary": req.change_summary,
                    "risk_level": req.risk_level.value,
                    "target_scope_code": req.target_scope_code,
                    "operation_type": req.operation_type.value,
                    "title": req.title,
                    "new_content": req.new_content,
                    "payload_hash": digest,
                },
            ),
        )

        publication = KnowledgePublication(
            approval_id=approval.id,
            lesson_reference=req.lesson_reference,
            target_scope_code=req.target_scope_code,
            operation_type=req.operation_type,
            payload_hash=digest,
            status=KnowledgePublicationStatus.PENDING,
            requested_by=req.created_by or agent_code,
            requested_at=datetime.now(timezone.utc),
        )
        publication = self._pub_repo.create(db, publication)
        self._audit.record(
            db,
            entity_type="knowledge_publication",
            entity_id=publication.id,
            action="KNOWLEDGE_CHANGE_PROPOSED",
            after={
                "approval_id": approval.id,
                "target_scope_code": req.target_scope_code,
                "operation_type": req.operation_type.value,
                "payload_hash": digest,
            },
            performed_by=req.created_by or agent_code,
        )
        db.commit()
        db.refresh(publication)
        return approval, publication

    # ---- publication -----------------------------------------------------

    def publish(self, db: Session, data: KnowledgePublicationCreate) -> KnowledgePublication:
        if data.actor_type != "human":
            self._audit.record(
                db,
                entity_type="approval",
                entity_id=data.approval_id,
                action="KNOWLEDGE_PUBLICATION_REQUESTED",
                after={"actor_type": data.actor_type, "result": "GOVERNANCE_VIOLATION"},
            )
            db.commit()
            raise GovernanceViolationException("publish_knowledge")

        approval = self._approvals.get(db, data.approval_id)
        publication = self._pub_repo.get_by_approval(db, data.approval_id)
        if publication is None:
            raise NotFoundError("KnowledgePublication", data.approval_id)
        return self._execute(db, approval, publication, data.published_by, retry=False)

    def retry(
        self, db: Session, publication_id: int, actor_type: str, published_by: str | None
    ) -> KnowledgePublication:
        if actor_type != "human":
            raise GovernanceViolationException("retry_knowledge_publication")
        publication = self._pub_repo.get(db, publication_id)
        if publication is None:
            raise NotFoundError("KnowledgePublication", publication_id)
        if publication.status == KnowledgePublicationStatus.PUBLISHED:
            return publication  # idempotent
        if publication.approval_id is None:
            raise NotFoundError("Approval", publication.approval_id)
        approval = self._approvals.get(db, publication.approval_id)
        self._audit.record(
            db,
            entity_type="knowledge_publication",
            entity_id=publication.id,
            action="KNOWLEDGE_PUBLICATION_RETRIED",
            after={"approval_id": approval.id, "status": publication.status.value},
            performed_by=published_by,
        )
        db.commit()
        return self._execute(db, approval, publication, published_by, retry=True)

    def get(self, db: Session, publication_id: int) -> KnowledgePublication:
        publication = self._pub_repo.get(db, publication_id)
        if publication is None:
            raise NotFoundError("KnowledgePublication", publication_id)
        return publication

    def get_by_approval(self, db: Session, approval_id: int) -> KnowledgePublication | None:
        return self._pub_repo.get_by_approval(db, approval_id)

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> tuple[list[KnowledgePublication], int]:
        return self._pub_repo.list(db, skip=skip, limit=limit)

    # ---- internals -------------------------------------------------------

    def _execute(
        self,
        db: Session,
        approval: Approval,
        publication: KnowledgePublication,
        published_by: str | None,
        *,
        retry: bool,
    ) -> KnowledgePublication:
        self._validate_write_enabled()
        if approval.approval_type != ApprovalType.KNOWLEDGE_APPROVAL:
            raise GovernanceViolationException("publish_knowledge (wrong approval type)")
        if approval.status != ApprovalStatus.APPROVED or approval.decision != "APPROVED":
            raise GovernanceViolationException("publish_knowledge (not human-approved)")
        if publication.target_scope_code not in self._access.writable_scopes():
            raise GovernanceViolationException("publish_knowledge (scope is not writable)")

        expected = self._hash_from_approval(approval)
        if publication.payload_hash != expected:
            raise GovernanceViolationException("publish_knowledge (approval payload changed)")

        # Idempotency: the same approved payload is never published twice.
        existing = self._pub_repo.find_successful(
            db, approval_id=approval.id, payload_hash=publication.payload_hash
        )
        if existing is not None:
            return existing

        publication.status = KnowledgePublicationStatus.IN_PROGRESS
        self._pub_repo.update(db, publication)

        payload = approval.payload or {}
        title = payload.get("title") or publication.target_scope_code
        content = payload.get("new_content") or ""
        try:
            if publication.operation_type == KnowledgeOperationType.PUBLISH:
                result = self._client.publish_approved_knowledge(
                    PublishRequest(
                        target_scope_code=publication.target_scope_code,
                        title=title,
                        content=content,
                        payload_hash=publication.payload_hash or "",
                        lesson_reference=publication.lesson_reference,
                        published_by=published_by,
                    )
                )
            else:
                result = self._client.create_knowledge_draft(
                    DraftRequest(
                        target_scope_code=publication.target_scope_code,
                        title=title,
                        content=content,
                        payload_hash=publication.payload_hash or "",
                        lesson_reference=publication.lesson_reference,
                        author=published_by,
                    )
                )
        except WeKnoraError as exc:
            publication.status = KnowledgePublicationStatus.FAILED
            publication.error_code = "WEKNORA_ERROR"
            publication.error_message = str(exc)
            self._pub_repo.update(db, publication)
            self._audit.record(
                db,
                entity_type="knowledge_publication",
                entity_id=publication.id,
                action="KNOWLEDGE_PUBLICATION_FAILED",
                after={"error_code": publication.error_code, "error_message": publication.error_message},
            )
            db.commit()
            db.refresh(publication)
            return publication

        succeeded = result.status in ("SUCCEEDED", "PUBLISHED", "COMPLETED")
        publication.external_operation_id = result.operation_id
        if succeeded:
            publication.status = KnowledgePublicationStatus.PUBLISHED
            publication.published_by = published_by
            publication.published_at = datetime.now(timezone.utc)
            publication.error_code = None
            publication.error_message = None
            action = "KNOWLEDGE_PUBLICATION_SUCCEEDED"
        else:
            publication.status = KnowledgePublicationStatus.FAILED
            publication.error_code = "WEKNORA_OPERATION_FAILED"
            publication.error_message = result.message
            action = "KNOWLEDGE_PUBLICATION_FAILED"

        self._pub_repo.update(db, publication)
        self._audit.record(
            db,
            entity_type="knowledge_publication",
            entity_id=publication.id,
            action=action,
            after={
                "status": publication.status.value,
                "external_operation_id": result.operation_id,
                "external_knowledge_id": result.external_knowledge_id,
            },
            performed_by=published_by,
        )
        db.commit()
        db.refresh(publication)
        return publication

    def _validate_write_enabled(self) -> None:
        if not settings.WEKNORA_ENABLE_WRITE:
            raise GovernanceViolationException("publish_knowledge (write disabled)")

    def _hash_from_approval(self, approval: Approval) -> str:
        payload = approval.payload or {}
        raw_op = payload.get("operation_type")
        try:
            operation = KnowledgeOperationType(raw_op)
        except ValueError:
            operation = KnowledgeOperationType.CREATE_DRAFT
        return _payload_hash(
            payload.get("target_scope_code") or "",
            operation,
            payload.get("title") or "",
            payload.get("new_content"),
        )
