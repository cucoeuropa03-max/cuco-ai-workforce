"""OfficeNotification persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.office_notification import OfficeNotification


class OfficeNotificationRepository(ABC):
    @abstractmethod
    def create(self, db: Session, n: OfficeNotification) -> OfficeNotification: ...

    @abstractmethod
    def list(self, db: Session, *, skip: int, limit: int, recipient_agent_id: int | None) -> tuple[list[OfficeNotification], int]: ...


class SQLAlchemyOfficeNotificationRepository(OfficeNotificationRepository):
    def create(self, db: Session, n: OfficeNotification) -> OfficeNotification:
        n.notification_code = f"TMP-{uuid4().hex[:8]}"
        db.add(n)
        db.flush()
        n.notification_code = f"NTF-{n.id:06d}"
        return n

    def list(self, db: Session, *, skip: int = 0, limit: int = 50, recipient_agent_id: int | None = None) -> tuple[list[OfficeNotification], int]:
        conditions = [OfficeNotification.deleted_at.is_(None)]
        if recipient_agent_id is not None:
            conditions.append(OfficeNotification.recipient_agent_id == recipient_agent_id)
        total = db.scalar(select(func.count()).select_from(OfficeNotification).where(*conditions)) or 0
        stmt = select(OfficeNotification).where(*conditions).order_by(OfficeNotification.id.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt)), total
