"""IntegrationOutboxEvent persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import OutboxStatus
from app.models.integration_outbox_event import IntegrationOutboxEvent


class OutboxEventRepository(ABC):
    @abstractmethod
    def create(self, db: Session, event: IntegrationOutboxEvent) -> IntegrationOutboxEvent: ...

    @abstractmethod
    def get(self, db: Session, event_id: int) -> IntegrationOutboxEvent | None: ...

    @abstractmethod
    def get_by_event_id(self, db: Session, event_id: str) -> IntegrationOutboxEvent | None: ...

    @abstractmethod
    def update(self, db: Session, event: IntegrationOutboxEvent) -> IntegrationOutboxEvent: ...

    @abstractmethod
    def list_pending(self, db: Session, now: datetime, limit: int) -> list[IntegrationOutboxEvent]: ...

    @abstractmethod
    def list(self, db: Session, *, skip: int, limit: int, status: OutboxStatus | None) -> tuple[list[IntegrationOutboxEvent], int]: ...


class SQLAlchemyOutboxEventRepository(OutboxEventRepository):
    def create(self, db: Session, event: IntegrationOutboxEvent) -> IntegrationOutboxEvent:
        db.add(event)
        db.flush()
        return event

    def get(self, db: Session, event_id: int) -> IntegrationOutboxEvent | None:
        return db.scalar(select(IntegrationOutboxEvent).where(
            IntegrationOutboxEvent.id == event_id, IntegrationOutboxEvent.deleted_at.is_(None)))

    def get_by_event_id(self, db: Session, event_id: str) -> IntegrationOutboxEvent | None:
        return db.scalar(select(IntegrationOutboxEvent).where(
            IntegrationOutboxEvent.event_id == event_id, IntegrationOutboxEvent.deleted_at.is_(None)))

    def update(self, db: Session, event: IntegrationOutboxEvent) -> IntegrationOutboxEvent:
        db.add(event)
        db.flush()
        return event

    def list_pending(self, db: Session, now: datetime, limit: int) -> list[IntegrationOutboxEvent]:
        stmt = (
            select(IntegrationOutboxEvent)
            .where(
                IntegrationOutboxEvent.deleted_at.is_(None),
                IntegrationOutboxEvent.status.in_([OutboxStatus.PENDING, OutboxStatus.FAILED]),
                (IntegrationOutboxEvent.next_attempt_at.is_(None)) | (IntegrationOutboxEvent.next_attempt_at <= now),
            )
            .order_by(IntegrationOutboxEvent.id)
            .limit(limit)
        )
        return list(db.scalars(stmt))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50, status: OutboxStatus | None = None) -> tuple[list[IntegrationOutboxEvent], int]:
        conditions = [IntegrationOutboxEvent.deleted_at.is_(None)]
        if status is not None:
            conditions.append(IntegrationOutboxEvent.status == status)
        total = db.scalar(select(func.count()).select_from(IntegrationOutboxEvent).where(*conditions)) or 0
        stmt = select(IntegrationOutboxEvent).where(*conditions).order_by(IntegrationOutboxEvent.id.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt)), total
