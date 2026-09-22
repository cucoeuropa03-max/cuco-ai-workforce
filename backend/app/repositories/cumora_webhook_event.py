"""CumoraWebhookEvent persistence (idempotency log)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cumora_webhook_event import CumoraWebhookEvent


class CumoraWebhookEventRepository(ABC):
    @abstractmethod
    def create(self, db: Session, event: CumoraWebhookEvent) -> CumoraWebhookEvent: ...

    @abstractmethod
    def get_by_event_id(self, db: Session, event_id: str) -> CumoraWebhookEvent | None: ...


class SQLAlchemyCumoraWebhookEventRepository(CumoraWebhookEventRepository):
    def create(self, db: Session, event: CumoraWebhookEvent) -> CumoraWebhookEvent:
        db.add(event)
        db.flush()
        return event

    def get_by_event_id(self, db: Session, event_id: str) -> CumoraWebhookEvent | None:
        return db.scalar(select(CumoraWebhookEvent).where(CumoraWebhookEvent.event_id == event_id))
