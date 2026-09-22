"""Case business logic: lifecycle, status machine, and audit integration."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.case import Case
from app.models.enums import CaseStatus
from app.repositories.case import CaseRepository, SQLAlchemyCaseRepository
from app.schemas.case import CaseAssign, CaseCreate, CaseUpdate
from app.services.audit import AuditService
from app.services.errors import InvalidTransitionError, NotFoundError
from app.services.serializers import model_to_dict

# Allowed status transitions. Terminal states (CLOSED, REJECTED) have no exit.
# NEW cannot jump directly to CLOSED — it must advance through the pipeline.
ALLOWED_TRANSITIONS: dict[CaseStatus, set[CaseStatus]] = {
    CaseStatus.NEW: {CaseStatus.CLASSIFIED, CaseStatus.ASSIGNED, CaseStatus.REJECTED},
    CaseStatus.CLASSIFIED: {CaseStatus.ASSIGNED, CaseStatus.REJECTED},
    CaseStatus.ASSIGNED: {CaseStatus.COLLECTING_EVIDENCE, CaseStatus.REJECTED},
    CaseStatus.COLLECTING_EVIDENCE: {CaseStatus.REVIEW, CaseStatus.REJECTED},
    CaseStatus.REVIEW: {CaseStatus.APPROVAL, CaseStatus.REJECTED},
    CaseStatus.APPROVAL: {CaseStatus.EXECUTION, CaseStatus.CLOSED, CaseStatus.REJECTED},
    CaseStatus.EXECUTION: {CaseStatus.CLOSED},
    CaseStatus.CLOSED: set(),
    CaseStatus.REJECTED: set(),
}


class CaseService:
    def __init__(
        self,
        repository: CaseRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyCaseRepository()
        self._audit = audit_service or AuditService()

    def create(self, db: Session, data: CaseCreate) -> Case:
        case = Case(**data.model_dump())
        case = self._repo.create(db, case)
        self._audit.record(
            db, entity_type="case", entity_id=case.id, action="CREATE",
            after=model_to_dict(case),
        )
        db.commit()
        db.refresh(case)
        return case

    def get(self, db: Session, case_id: int) -> Case:
        return self._get_or_raise(db, case_id)

    def list(self, db: Session, **filters) -> tuple[list[Case], int]:
        return self._repo.list(db, **filters)

    def update(self, db: Session, case_id: int, data: CaseUpdate) -> Case:
        case = self._get_or_raise(db, case_id)
        before = model_to_dict(case)

        changes = {
            k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None
        }
        new_status = changes.get("status")
        if new_status is not None and new_status != case.status:
            self._ensure_transition(case.status, new_status)

        for field, value in changes.items():
            setattr(case, field, value)

        self._repo.update(db, case)
        self._audit.record(
            db, entity_type="case", entity_id=case.id, action="UPDATE",
            before=before, after=model_to_dict(case),
        )
        db.commit()
        db.refresh(case)
        return case

    def close(self, db: Session, case_id: int) -> Case:
        case = self._get_or_raise(db, case_id)
        before = model_to_dict(case)
        self._ensure_transition(case.status, CaseStatus.CLOSED)

        case.status = CaseStatus.CLOSED
        case.closed_at = datetime.now(timezone.utc)

        self._repo.update(db, case)
        self._audit.record(
            db, entity_type="case", entity_id=case.id, action="CLOSE",
            before=before, after=model_to_dict(case),
        )
        db.commit()
        db.refresh(case)
        return case

    def assign(self, db: Session, case_id: int, data: CaseAssign) -> Case:
        case = self._get_or_raise(db, case_id)
        before = model_to_dict(case)

        if data.assigned_agent is not None:
            case.assigned_agent = data.assigned_agent
        if data.owner is not None:
            case.owner = data.owner
        if case.status in (CaseStatus.NEW, CaseStatus.CLASSIFIED):
            case.status = CaseStatus.ASSIGNED

        self._repo.update(db, case)
        self._audit.record(
            db, entity_type="case", entity_id=case.id, action="ASSIGN",
            before=before, after=model_to_dict(case),
        )
        db.commit()
        db.refresh(case)
        return case

    def _get_or_raise(self, db: Session, case_id: int) -> Case:
        case = self._repo.get(db, case_id)
        if case is None:
            raise NotFoundError("Case", case_id)
        return case

    def _ensure_transition(self, current: CaseStatus, target: CaseStatus) -> None:
        if target not in ALLOWED_TRANSITIONS.get(current, set()):
            raise InvalidTransitionError(current.value, target.value)
