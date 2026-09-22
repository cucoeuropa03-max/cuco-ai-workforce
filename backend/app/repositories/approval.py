"""Approval persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.enums import ApprovalStatus, ApprovalType, CasePriority, RiskLevel


class ApprovalRepository(ABC):
    """Interface for Approval persistence (PostgreSQL-ready)."""

    @abstractmethod
    def create(self, db: Session, approval: Approval) -> Approval: ...

    @abstractmethod
    def get(self, db: Session, approval_id: int) -> Approval | None: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        approval_type: ApprovalType | None,
        status: ApprovalStatus | None,
        risk_level: RiskLevel | None,
        priority: CasePriority | None,
        case_id: int | None,
        search: str | None,
    ) -> tuple[list[Approval], int]: ...

    @abstractmethod
    def update(self, db: Session, approval: Approval) -> Approval: ...

    @abstractmethod
    def soft_delete(self, db: Session, approval: Approval) -> Approval: ...

    @abstractmethod
    def find_expired(self, db: Session, now: datetime) -> list[Approval]: ...


class SQLAlchemyApprovalRepository(ApprovalRepository):
    def create(self, db: Session, approval: Approval) -> Approval:
        approval.approval_number = f"TMP-{uuid4().hex[:8]}"
        db.add(approval)
        db.flush()
        approval.approval_number = f"APR-{datetime.now(timezone.utc).year}-{approval.id:04d}"
        return approval

    def get(self, db: Session, approval_id: int) -> Approval | None:
        stmt = select(Approval).where(
            Approval.id == approval_id, Approval.deleted_at.is_(None)
        )
        return db.scalar(stmt)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        approval_type: ApprovalType | None = None,
        status: ApprovalStatus | None = None,
        risk_level: RiskLevel | None = None,
        priority: CasePriority | None = None,
        case_id: int | None = None,
        search: str | None = None,
    ) -> tuple[list[Approval], int]:
        conditions = [Approval.deleted_at.is_(None)]
        if approval_type is not None:
            conditions.append(Approval.approval_type == approval_type)
        if status is not None:
            conditions.append(Approval.status == status)
        if risk_level is not None:
            conditions.append(Approval.risk_level == risk_level)
        if priority is not None:
            conditions.append(Approval.priority == priority)
        if case_id is not None:
            conditions.append(Approval.case_id == case_id)
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(Approval.approval_number.ilike(like), Approval.title.ilike(like))
            )

        total = db.scalar(select(func.count()).select_from(Approval).where(*conditions)) or 0
        stmt = (
            select(Approval)
            .where(*conditions)
            .order_by(Approval.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def update(self, db: Session, approval: Approval) -> Approval:
        db.add(approval)
        db.flush()
        return approval

    def soft_delete(self, db: Session, approval: Approval) -> Approval:
        approval.deleted_at = datetime.now(timezone.utc)
        db.add(approval)
        db.flush()
        return approval

    def find_expired(self, db: Session, now: datetime) -> list[Approval]:
        stmt = select(Approval).where(
            Approval.deleted_at.is_(None),
            Approval.expires_at.isnot(None),
            Approval.expires_at <= now,
            Approval.status.in_(
                [
                    ApprovalStatus.PENDING,
                    ApprovalStatus.UNDER_REVIEW,
                    ApprovalStatus.NEED_INFORMATION,
                ]
            ),
        )
        return list(db.scalars(stmt))
