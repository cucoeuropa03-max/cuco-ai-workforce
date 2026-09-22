"""Case persistence — interface + SQLAlchemy implementation.

All queries filter on ``deleted_at IS NULL`` (soft delete only).
"""
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.case import Case
from app.models.enums import CasePriority, CaseStatus, CaseType, RiskLevel


class CaseRepository(ABC):
    """Interface for Case persistence (PostgreSQL-ready)."""

    @abstractmethod
    def create(self, db: Session, case: Case) -> Case: ...

    @abstractmethod
    def get(self, db: Session, case_id: int) -> Case | None: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        case_type: CaseType | None,
        status: CaseStatus | None,
        risk_level: RiskLevel | None,
        priority: CasePriority | None,
        platform: str | None,
        search: str | None,
    ) -> tuple[list[Case], int]: ...

    @abstractmethod
    def update(self, db: Session, case: Case) -> Case: ...

    @abstractmethod
    def soft_delete(self, db: Session, case: Case) -> Case: ...

    @abstractmethod
    def count_by_status(self, db: Session) -> dict[str, int]: ...


class SQLAlchemyCaseRepository(CaseRepository):
    """SQLAlchemy 2 implementation of :class:`CaseRepository`."""

    def create(self, db: Session, case: Case) -> Case:
        case.case_number = f"TMP-{uuid4().hex[:8]}"
        db.add(case)
        db.flush()
        case.case_number = f"CASE-{datetime.now(timezone.utc).year}-{case.id:04d}"
        return case

    def get(self, db: Session, case_id: int) -> Case | None:
        stmt = select(Case).where(Case.id == case_id, Case.deleted_at.is_(None))
        return db.scalar(stmt)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        case_type: CaseType | None = None,
        status: CaseStatus | None = None,
        risk_level: RiskLevel | None = None,
        priority: CasePriority | None = None,
        platform: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Case], int]:
        conditions = [Case.deleted_at.is_(None)]
        if case_type is not None:
            conditions.append(Case.case_type == case_type)
        if status is not None:
            conditions.append(Case.status == status)
        if risk_level is not None:
            conditions.append(Case.risk_level == risk_level)
        if priority is not None:
            conditions.append(Case.priority == priority)
        if platform:
            conditions.append(Case.platform == platform)
        if search:
            like = f"%{search}%"
            conditions.append(or_(Case.case_number.ilike(like), Case.title.ilike(like)))

        total = db.scalar(select(func.count()).select_from(Case).where(*conditions)) or 0
        stmt = (
            select(Case)
            .where(*conditions)
            .order_by(Case.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def update(self, db: Session, case: Case) -> Case:
        db.add(case)
        db.flush()
        return case

    def soft_delete(self, db: Session, case: Case) -> Case:
        case.deleted_at = datetime.now(timezone.utc)
        db.add(case)
        db.flush()
        return case

    def count_by_status(self, db: Session) -> dict[str, int]:
        rows = db.execute(
            select(Case.status, func.count())
            .where(Case.deleted_at.is_(None))
            .group_by(Case.status)
        ).all()
        return {status.value: count for status, count in rows}
