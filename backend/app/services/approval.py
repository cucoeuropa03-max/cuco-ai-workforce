"""Approval business logic — the governance gatekeeper."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.enums import ApprovalEvent, ApprovalStatus
from app.repositories.approval import ApprovalRepository, SQLAlchemyApprovalRepository
from app.schemas.approval import ApprovalCreate, ApprovalDecision
from app.services.approval_engine import ApprovalEngine
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.serializers import model_to_dict


class ApprovalService:
    def __init__(
        self,
        repository: ApprovalRepository | None = None,
        audit_service: AuditService | None = None,
        engine: ApprovalEngine | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyApprovalRepository()
        self._audit = audit_service or AuditService()
        self._engine = engine or ApprovalEngine()

    def create(self, db: Session, data: ApprovalCreate) -> Approval:
        self._engine.validate_payload(data.approval_type, data.payload)
        risk = self._engine.determine_risk(data.approval_type, data.payload, data.risk_level)

        amount = data.amount
        if amount is None:
            raw = data.payload.get("refund_amount")
            if raw not in (None, ""):
                amount = float(raw)

        approval = Approval(
            approval_type=data.approval_type,
            title=data.title,
            summary=data.summary,
            description=data.description,
            case_id=data.case_id,
            created_by=data.created_by,
            created_by_agent=data.created_by_agent,
            assigned_reviewer=data.assigned_reviewer,
            status=ApprovalStatus.PENDING,
            risk_level=risk,
            priority=data.priority,
            amount=amount,
            currency=data.currency,
            expires_at=data.expires_at,
            payload=data.payload,
            requested_at=datetime.now(timezone.utc),
        )
        approval = self._repo.create(db, approval)
        self._audit.record(
            db, entity_type="approval", entity_id=approval.id,
            action=ApprovalEvent.APPROVAL_CREATED.value, after=model_to_dict(approval),
        )
        db.commit()
        db.refresh(approval)
        return approval

    def get(self, db: Session, approval_id: int) -> Approval:
        self._auto_expire(db)
        approval = self._repo.get(db, approval_id)
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        return approval

    def list(self, db: Session, **filters) -> tuple[list[Approval], int]:
        self._auto_expire(db)
        return self._repo.list(db, **filters)

    def approve(self, db: Session, approval_id: int, decision: ApprovalDecision) -> Approval:
        return self._decide(
            db, approval_id, decision, ApprovalStatus.APPROVED,
            ApprovalEvent.APPROVAL_APPROVED, "approved_at",
        )

    def reject(self, db: Session, approval_id: int, decision: ApprovalDecision) -> Approval:
        return self._decide(
            db, approval_id, decision, ApprovalStatus.REJECTED,
            ApprovalEvent.APPROVAL_REJECTED, "rejected_at",
        )

    def need_info(self, db: Session, approval_id: int, decision: ApprovalDecision) -> Approval:
        return self._decide(
            db, approval_id, decision, ApprovalStatus.NEED_INFORMATION,
            ApprovalEvent.APPROVAL_MORE_INFO, None,
        )

    def expire(self, db: Session, approval_id: int) -> Approval:
        approval = self._get_or_raise(db, approval_id)
        before = model_to_dict(approval)
        approval.status = ApprovalStatus.EXPIRED
        approval.decision = ApprovalStatus.EXPIRED.value
        self._repo.update(db, approval)
        self._audit.record(
            db, entity_type="approval", entity_id=approval.id,
            action=ApprovalEvent.APPROVAL_EXPIRED.value, before=before, after=model_to_dict(approval),
        )
        db.commit()
        db.refresh(approval)
        return approval

    def history(self, db: Session, approval_id: int) -> list[AuditLog]:
        self.get(db, approval_id)
        items, _ = self._audit.list(db, entity_type="approval", entity_id=approval_id, skip=0, limit=500)
        return items

    def _decide(
        self,
        db: Session,
        approval_id: int,
        decision: ApprovalDecision,
        target_status: ApprovalStatus,
        event: ApprovalEvent,
        timestamp_field: str | None,
    ) -> Approval:
        approval = self._get_or_raise(db, approval_id)

        try:
            self._engine.validate_governance(approval, decision.actor_type)
        except GovernanceViolationException as exc:
            self._audit.record(
                db, entity_type="approval", entity_id=approval.id,
                action=ApprovalEvent.GOVERNANCE_VIOLATION.value,
                after={"action": exc.action, "actor_type": decision.actor_type},
            )
            db.commit()
            raise

        self._engine.validate_workflow(approval)
        before = model_to_dict(approval)

        approval.status = target_status
        approval.decision = target_status.value
        approval.decision_comment = decision.comment
        if decision.reviewer:
            approval.assigned_reviewer = decision.reviewer
        if timestamp_field:
            setattr(approval, timestamp_field, datetime.now(timezone.utc))

        self._repo.update(db, approval)
        self._audit.record(
            db, entity_type="approval", entity_id=approval.id,
            action=event.value, before=before, after=model_to_dict(approval),
        )
        db.commit()
        db.refresh(approval)
        return approval

    def _auto_expire(self, db: Session) -> None:
        now = datetime.now(timezone.utc)
        for approval in self._repo.find_expired(db, now):
            before = model_to_dict(approval)
            approval.status = ApprovalStatus.EXPIRED
            approval.decision = ApprovalStatus.EXPIRED.value
            self._repo.update(db, approval)
            self._audit.record(
                db, entity_type="approval", entity_id=approval.id,
                action=ApprovalEvent.APPROVAL_EXPIRED.value, before=before, after=model_to_dict(approval),
            )
        db.commit()

    def _get_or_raise(self, db: Session, approval_id: int) -> Approval:
        approval = self._repo.get(db, approval_id)
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        return approval
