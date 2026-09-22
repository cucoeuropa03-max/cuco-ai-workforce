"""Knowledge change proposal — the bridge from an approved lesson to a human-
approved, Phase-4-published knowledge change.

Approval and publication stay strictly separate. The service reuses Phase 3
ApprovalService and Phase 4 KnowledgePublicationService — never re-implements
them.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import (
    ApprovalStatus,
    ApprovalType,
    KnowledgeOperationType,
    KnowledgeProposalStatus,
    KnowledgePublicationStatus,
    LessonStatus,
)
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.knowledge_publication import KnowledgePublication
from app.repositories.knowledge_change_proposal import (
    KnowledgeChangeProposalRepository,
    SQLAlchemyKnowledgeChangeProposalRepository,
)
from app.repositories.knowledge_publication import (
    KnowledgePublicationRepository,
    SQLAlchemyKnowledgePublicationRepository,
)
from app.schemas.approval import ApprovalCreate
from app.schemas.knowledge_change_proposal import (
    KnowledgeChangeProposalCreate,
    KnowledgeChangeProposalUpdate,
)
from app.schemas.knowledge_publication import KnowledgePublicationCreate
from app.services.approval import ApprovalService
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.knowledge_publication_service import (
    KnowledgePublicationService,
    _payload_hash,
)
from app.services.lesson_candidate import LessonCandidateService


class KnowledgeChangeProposalService:
    def __init__(
        self,
        proposal_repo: KnowledgeChangeProposalRepository | None = None,
        publication_repo: KnowledgePublicationRepository | None = None,
        lesson_service: LessonCandidateService | None = None,
        approval_service: ApprovalService | None = None,
        publication_service: KnowledgePublicationService | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._repo = proposal_repo or SQLAlchemyKnowledgeChangeProposalRepository()
        self._pub_repo = publication_repo or SQLAlchemyKnowledgePublicationRepository()
        self._lessons = lesson_service or LessonCandidateService()
        self._approvals = approval_service or ApprovalService()
        self._publication = publication_service or KnowledgePublicationService()
        self._audit = audit_service or AuditService()

    def create(self, db: Session, req: KnowledgeChangeProposalCreate) -> KnowledgeChangeProposal:
        if req.source_lesson_id is not None:
            lesson = self._lessons.get(db, req.source_lesson_id)
            if lesson.status != LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL:
                raise GovernanceViolationException("proposal_from_unapproved_lesson")
        proposal = KnowledgeChangeProposal(
            source_lesson_id=req.source_lesson_id,
            source_case_id=None,
            proposed_by_agent_id=req.proposed_by_agent_id,
            proposal_type=req.proposal_type,
            target_scope_code=req.target_scope_code,
            title=req.title,
            proposed_content=req.proposed_content,
            change_summary=req.change_summary,
            business_reason=req.business_reason,
            affected_sop_codes=req.affected_sop_codes,
            affected_platforms=req.affected_platforms,
            risk_level=req.risk_level,
            status=KnowledgeProposalStatus.DRAFT,
        )
        proposal = self._repo.create(db, proposal)
        self._audit.record(
            db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
            action="KNOWLEDGE_CHANGE_PROPOSAL_CREATED",
            after={"proposal_number": proposal.proposal_number, "target_scope": proposal.target_scope_code},
        )
        db.commit()
        db.refresh(proposal)
        return proposal

    def get(self, db: Session, proposal_id: int) -> KnowledgeChangeProposal:
        proposal = self._repo.get(db, proposal_id)
        if proposal is None:
            raise NotFoundError("KnowledgeChangeProposal", proposal_id)
        return proposal

    def list(self, db: Session, **filters) -> tuple[list[KnowledgeChangeProposal], int]:
        return self._repo.list(db, **filters)

    def update(self, db: Session, proposal_id: int, req: KnowledgeChangeProposalUpdate) -> KnowledgeChangeProposal:
        proposal = self.get(db, proposal_id)
        before = proposal.status.value
        if proposal.status in (
            KnowledgeProposalStatus.APPROVAL_PENDING,
            KnowledgeProposalStatus.APPROVED,
            KnowledgeProposalStatus.PUBLICATION_PENDING,
            KnowledgeProposalStatus.PUBLISHED,
        ):
            # Modifying an already-submitted proposal invalidates its approval.
            proposal.status = KnowledgeProposalStatus.READY_FOR_REVIEW
            proposal.approval_id = None
            proposal.payload_hash = None
            self._audit.record(
                db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
                action="KNOWLEDGE_PROPOSAL_INVALIDATED",
                before={"status": before}, after={"status": proposal.status.value},
            )
        data = req.model_dump(exclude_unset=True)
        for key, value in data.items():
            if value is not None:
                setattr(proposal, key, value)
        proposal = self._repo.update(db, proposal)
        self._audit.record(
            db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
            action="KNOWLEDGE_CHANGE_PROPOSAL_UPDATED",
            after={"status": proposal.status.value},
        )
        db.commit()
        db.refresh(proposal)
        return proposal

    def submit_for_approval(self, db: Session, proposal_id: int, *, actor_type: str = "human", comment: str | None = None) -> KnowledgeChangeProposal:
        proposal = self.get(db, proposal_id)
        digest = _payload_hash(
            proposal.target_scope_code,
            KnowledgeOperationType.PUBLISH,
            proposal.title,
            proposal.proposed_content,
        )
        proposal.payload_hash = digest

        approval = self._approvals.create(
            db,
            ApprovalCreate(
                approval_type=ApprovalType.KNOWLEDGE_APPROVAL,
                title=proposal.title,
                summary=proposal.change_summary,
                case_id=proposal.source_case_id,
                created_by=comment or "human",
                created_by_agent=None,
                risk_level=proposal.risk_level,
                payload={
                    "lesson_reference": proposal.source_lesson_id or proposal.proposal_number,
                    "affected_knowledge": proposal.title,
                    "change_summary": proposal.change_summary or proposal.title,
                    "risk_level": proposal.risk_level.value,
                    "target_scope_code": proposal.target_scope_code,
                    "operation_type": KnowledgeOperationType.PUBLISH.value,
                    "title": proposal.title,
                    "new_content": proposal.proposed_content or "",
                    "payload_hash": digest,
                },
            ),
        )
        proposal.approval_id = approval.id
        proposal.status = KnowledgeProposalStatus.APPROVAL_PENDING
        proposal.submitted_at = datetime.now(timezone.utc)
        proposal = self._repo.update(db, proposal)

        # Pre-create the Phase 4 KnowledgePublication row (PENDING) so the
        # existing KnowledgePublicationService.publish() can drive the write.
        self._pub_repo.create(
            db,
            KnowledgePublication(
                approval_id=approval.id,
                lesson_reference=str(proposal.source_lesson_id) if proposal.source_lesson_id else None,
                target_scope_code=proposal.target_scope_code,
                operation_type=KnowledgeOperationType.PUBLISH,
                payload_hash=digest,
                status=KnowledgePublicationStatus.PENDING,
                requested_by="human",
                requested_at=datetime.now(timezone.utc),
            ),
        )

        self._audit.record(
            db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
            action="KNOWLEDGE_CHANGE_PROPOSAL_SUBMITTED",
            after={"approval_id": approval.id, "payload_hash": digest},
        )
        self._audit.record(
            db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
            action="KNOWLEDGE_APPROVAL_LINKED", after={"approval_id": approval.id},
        )
        db.commit()
        db.refresh(proposal)
        return proposal

    def publish(self, db: Session, proposal_id: int, *, actor_type: str = "human") -> KnowledgeChangeProposal:
        if actor_type != "human":
            raise GovernanceViolationException("publish_knowledge_proposal")
        proposal = self.get(db, proposal_id)
        if proposal.approval_id is None:
            raise GovernanceViolationException("publish_unsubmitted_proposal")
        approval = self._approvals.get(db, proposal.approval_id)
        if approval.status != ApprovalStatus.APPROVED:
            raise GovernanceViolationException("publish_unapproved_proposal")

        digest = _payload_hash(
            proposal.target_scope_code,
            KnowledgeOperationType.PUBLISH,
            proposal.title,
            proposal.proposed_content,
        )
        if proposal.payload_hash != digest:
            proposal.status = KnowledgeProposalStatus.READY_FOR_REVIEW
            proposal.approval_id = None
            proposal.payload_hash = None
            self._repo.update(db, proposal)
            self._audit.record(
                db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
                action="KNOWLEDGE_PROPOSAL_INVALIDATED",
                after={"reason": "payload_hash_mismatch"},
            )
            db.commit()
            raise GovernanceViolationException("publish_payload_changed")

        publication = self._publication.publish(
            db, KnowledgePublicationCreate(approval_id=proposal.approval_id, actor_type="human", published_by="human-reviewer")
        )
        proposal.publication_id = publication.id
        if publication.status == KnowledgePublicationStatus.PUBLISHED:
            proposal.status = KnowledgeProposalStatus.PUBLISHED
            proposal.published_at = datetime.now(timezone.utc)
            self._mark_lesson_merged(db, proposal)
            action = "KNOWLEDGE_PUBLICATION_LINKED"
        else:
            proposal.status = KnowledgeProposalStatus.PUBLICATION_FAILED
            action = "KNOWLEDGE_PROPOSAL_UPDATED"
        proposal = self._repo.update(db, proposal)
        self._audit.record(
            db, entity_type="knowledge_change_proposal", entity_id=proposal.id,
            action=action,
            after={"status": proposal.status.value, "publication_id": publication.id},
        )
        db.commit()
        db.refresh(proposal)
        return proposal

    def _mark_lesson_merged(self, db: Session, proposal: KnowledgeChangeProposal) -> None:
        if proposal.source_lesson_id is None:
            return
        lesson = self._lessons.get(db, proposal.source_lesson_id)
        if lesson.status in (LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL, LessonStatus.MERGED):
            self._lessons.set_status(db, lesson.id, LessonStatus.MERGED)
