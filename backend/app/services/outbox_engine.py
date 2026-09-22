"""Transactional Outbox engine for Cumora sync (Phase 7).

Business transactions write an OutboxEvent in the same DB transaction; a worker
later dispatches it to Cumora. Retries use configurable backoff; after the max
attempts the event goes DEAD_LETTER. Same event_id is idempotent.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import yaml
from sqlalchemy.orm import Session

from app.integrations.cumora.base_client import CumoraClient
from app.integrations.cumora.exceptions import CumoraError
from app.models.enums import IntegrationType, OutboxStatus
from app.models.integration_outbox_event import IntegrationOutboxEvent
from app.repositories.integration_outbox_event import (
    OutboxEventRepository,
    SQLAlchemyOutboxEventRepository,
)
from app.services.audit import AuditService

_RETRY_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "config" / "integration_retry_rules.yaml"


def _retry_rules() -> dict:
    with open(_RETRY_PATH, "r", encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("outbox", {})


class OutboxEngine:
    def __init__(
        self,
        repository: OutboxEventRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyOutboxEventRepository()
        self._audit = audit_service or AuditService()

    def enqueue(
        self, db: Session, *, aggregate_type: str, aggregate_id: int,
        event_type: str, payload: dict, integration_type: IntegrationType = IntegrationType.CUMORA,
    ) -> IntegrationOutboxEvent:
        event = IntegrationOutboxEvent(
            event_id=uuid4().hex,
            integration_type=integration_type,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            payload=payload,
            status=OutboxStatus.PENDING,
            attempt_count=0,
            next_attempt_at=datetime.now(timezone.utc),
        )
        event = self._repo.create(db, event)
        self._audit.record(db, entity_type="integration_outbox_event", entity_id=event.id,
                           action="OUTBOX_EVENT_CREATED", after={"event_id": event.event_id, "event_type": event_type})
        return event

    def process_due(self, db: Session, client: CumoraClient, limit: int = 50) -> int:
        now = datetime.now(timezone.utc)
        events = self._repo.list_pending(db, now, limit)
        processed = 0
        for event in events:
            self.process(db, event, client)
            processed += 1
        db.commit()
        return processed

    def process(self, db: Session, event: IntegrationOutboxEvent, client: CumoraClient) -> IntegrationOutboxEvent:
        event.status = OutboxStatus.PROCESSING
        event.last_attempt_at = datetime.now(timezone.utc)
        self._repo.update(db, event)
        try:
            self._dispatch(db, event, client)
            event.status = OutboxStatus.SUCCEEDED
            event.processed_at = datetime.now(timezone.utc)
            event.error_code = None
            event.error_message = None
            self._repo.update(db, event)
            self._audit.record(db, entity_type="integration_outbox_event", entity_id=event.id,
                               action="OUTBOX_EVENT_SUCCEEDED", after={"event_id": event.event_id})
        except CumoraError as exc:
            event.attempt_count += 1
            rules = _retry_rules()
            max_attempts = int(rules.get("max_attempts", 5))
            event.error_code = "CUMORA_ERROR"
            event.error_message = str(exc)
            if event.attempt_count >= max_attempts:
                event.status = OutboxStatus.DEAD_LETTER
                self._repo.update(db, event)
                self._audit.record(db, entity_type="integration_outbox_event", entity_id=event.id,
                                   action="OUTBOX_EVENT_DEAD_LETTER", after={"event_id": event.event_id, "attempts": event.attempt_count})
            else:
                event.status = OutboxStatus.FAILED
                event.next_attempt_at = datetime.now(timezone.utc) + timedelta(
                    seconds=min(int(rules.get("base_backoff_seconds", 5)) * (int(rules.get("backoff_multiplier", 2)) ** (event.attempt_count - 1)),
                                int(rules.get("max_backoff_seconds", 300)))
                )
                self._repo.update(db, event)
                self._audit.record(db, entity_type="integration_outbox_event", entity_id=event.id,
                                   action="OUTBOX_EVENT_FAILED", after={"event_id": event.event_id, "attempts": event.attempt_count})
        return event

    def retry(self, db: Session, event_id: int) -> IntegrationOutboxEvent:
        event = self._repo.get(db, event_id)
        if event is None:
            from app.services.errors import NotFoundError
            raise NotFoundError("IntegrationOutboxEvent", event_id)
        event.status = OutboxStatus.PENDING
        event.next_attempt_at = datetime.now(timezone.utc)
        event.error_code = None
        event.error_message = None
        event = self._repo.update(db, event)
        self._audit.record(db, entity_type="integration_outbox_event", entity_id=event.id,
                           action="OUTBOX_EVENT_RETRIED", after={"event_id": event.event_id})
        db.commit()
        return event

    def cancel(self, db: Session, event_id: int) -> IntegrationOutboxEvent:
        event = self._repo.get(db, event_id)
        if event is None:
            from app.services.errors import NotFoundError
            raise NotFoundError("IntegrationOutboxEvent", event_id)
        event.status = OutboxStatus.CANCELLED
        event = self._repo.update(db, event)
        db.commit()
        return event

    def _dispatch(self, db: Session, event: IntegrationOutboxEvent, client: CumoraClient) -> None:
        et = event.event_type
        p = event.payload or {}
        from app.integrations.cumora.models import (
            CreateCaseRoomRequest, PostActivityRequest, PostSystemMessageRequest, SendNotificationRequest,
        )
        if et == "case_room_create":
            client.create_case_room(CreateCaseRoomRequest(**p))
        elif et == "case_room_archive":
            client.archive_case_room(p.get("room_id", ""))
        elif et == "activity":
            client.post_activity(PostActivityRequest(**p))
        elif et == "notification":
            client.send_notification(SendNotificationRequest(**p))
        elif et == "system_message":
            client.post_system_message(PostSystemMessageRequest(**p))
        else:
            from app.integrations.cumora.exceptions import UnsupportedOperationError
            raise UnsupportedOperationError(f"Unknown outbox event type: {et}")
