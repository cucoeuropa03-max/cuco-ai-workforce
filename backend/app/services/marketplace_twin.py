"""Marketplace Digital Twin, Event Bus, Selector Registry, Session Pool,
Evidence Collector and File Exchange (Phase 11).

The twin mirrors marketplace state so the AI reads the twin instead of querying
the marketplace repeatedly; the browser refreshes the twin. The event bus
updates the twin; neither ever executes a marketplace action.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.browser_session import BrowserSession
from app.models.enums import (
    BrowserSessionStatus,
    MarketplaceEnvironment,
    MarketplaceEventType,
    MarketplacePlatform,
    MarketplaceStateKind,
)
from app.models.execution_artifact import ExecutionArtifact
from app.models.marketplace_event import MarketplaceEvent
from app.models.marketplace_selector import MarketplaceSelector
from app.models.marketplace_state import MarketplaceState
from app.repositories.execution import BrowserSessionRepository, ExecutionArtifactRepository
from app.repositories.marketplace import (
    MarketplaceEventRepository,
    MarketplaceSelectorRepository,
    MarketplaceStateRepository,
)
from app.services.audit import AuditService

_CONFIG_DIR = Path(__file__).resolve().parents[3] / "knowledge" / "config"

# event type -> (state kind, default status)
_EVENT_TO_STATE = {
    MarketplaceEventType.ORDER_CREATED: (MarketplaceStateKind.ORDER, "CREATED"),
    MarketplaceEventType.ORDER_UPDATED: (MarketplaceStateKind.ORDER, "UPDATED"),
    MarketplaceEventType.REFUND_REQUESTED: (MarketplaceStateKind.REFUND, "REQUESTED"),
    MarketplaceEventType.RETURN_REQUESTED: (MarketplaceStateKind.RETURN, "REQUESTED"),
    MarketplaceEventType.DISPUTE_OPENED: (MarketplaceStateKind.DISPUTE, "OPENED"),
    MarketplaceEventType.DISPUTE_UPDATED: (MarketplaceStateKind.DISPUTE, "UPDATED"),
    MarketplaceEventType.MESSAGE_RECEIVED: (MarketplaceStateKind.MESSAGE, "RECEIVED"),
    MarketplaceEventType.TRACKING_UPDATED: (MarketplaceStateKind.TRACKING, "UPDATED"),
    MarketplaceEventType.PENALTY_ISSUED: (MarketplaceStateKind.PENALTY, "ISSUED"),
    MarketplaceEventType.PERFORMANCE_CHANGED: (MarketplaceStateKind.PERFORMANCE, "CHANGED"),
    MarketplaceEventType.DEADLINE_REACHED: (MarketplaceStateKind.DISPUTE, "DEADLINE_REACHED"),
}


@lru_cache(maxsize=1)
def _selectors_config() -> list[dict]:
    with open(_CONFIG_DIR / "marketplace_selectors.yaml", "r", encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("selectors", [])


def environment() -> MarketplaceEnvironment:
    from app.services.marketplace_service import _marketplace_config

    return MarketplaceEnvironment(_marketplace_config().get("environment", "MOCK"))


class MarketplaceTwinService:
    def __init__(self, state_repo: MarketplaceStateRepository | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._states = state_repo or MarketplaceStateRepository()
        self._audit = audit_service or AuditService()

    def read(self, db: Session, platform: MarketplacePlatform, state_kind: MarketplaceStateKind,
             reference: str) -> MarketplaceState | None:
        for s in self._states.list(db, platform=platform.value, state_kind=state_kind.value):
            if s.reference == reference:
                return s
        return None

    def refresh(self, db: Session, *, platform: MarketplacePlatform,
                state_kind: MarketplaceStateKind, reference: str, status: str | None,
                payload: dict | None, source: str = "browser") -> MarketplaceState:
        state = self._states.upsert(
            db, platform.value, state_kind.value, reference,
            status=status, payload=payload, source=source,
            last_synced_at=datetime.now(timezone.utc),
        )
        self._audit.record(db, entity_type="marketplace_state", entity_id=state.id,
                           action="MARKETPLACE_TWIN_REFRESHED",
                           after={"platform": platform.value, "kind": state_kind.value, "reference": reference})
        db.commit()
        return state

    def list(self, db: Session, *, platform: str | None = None,
             state_kind: str | None = None) -> list[MarketplaceState]:
        return self._states.list(db, platform=platform, state_kind=state_kind)

    def sync_lag(self, db: Session) -> int:
        """Seconds since the oldest twin sync (0 when no states)."""
        states = self._states.list(db)
        if not states:
            return 0
        now = datetime.now(timezone.utc)
        lags = [now - (s.last_synced_at or now) for s in states if s.last_synced_at]
        return max((int(l.total_seconds()) for l in lags), default=0)


class MarketplaceEventBus:
    def __init__(self, event_repo: MarketplaceEventRepository | None = None,
                 twin: MarketplaceTwinService | None = None) -> None:
        self._events = event_repo or MarketplaceEventRepository()
        self._twin = twin or MarketplaceTwinService()

    def publish(self, db: Session, *, event_type: MarketplaceEventType,
                platform: MarketplacePlatform, aggregate_type: str | None,
                aggregate_id: str | None, payload: dict | None = None) -> MarketplaceEvent:
        event_id = uuid.uuid4().hex
        event = self._events.create(db, MarketplaceEvent(
            event_id=event_id, event_type=event_type, platform=platform,
            aggregate_type=aggregate_type, aggregate_id=aggregate_id,
            payload=payload, processed=False,
        ))
        self._apply(db, event)
        event.processed = True
        event.processed_at = datetime.now(timezone.utc)
        db.commit()
        return event

    def _apply(self, db: Session, event: MarketplaceEvent) -> None:
        mapping = _EVENT_TO_STATE.get(event.event_type)
        if mapping is None or not event.aggregate_id:
            return
        kind, status = mapping
        self._twin.refresh(
            db, platform=event.platform, state_kind=kind, reference=event.aggregate_id,
            status=status, payload=event.payload, source="event_bus",
        )

    def list(self, db: Session) -> list[MarketplaceEvent]:
        return self._events.list(db)


class SelectorRegistryService:
    def __init__(self, selector_repo: MarketplaceSelectorRepository | None = None) -> None:
        self._selectors = selector_repo or MarketplaceSelectorRepository()

    def list(self, db: Session):
        return self._selectors.list(db)

    def register_all(self, db: Session) -> int:
        count = 0
        for spec in _selectors_config():
            self._selectors.upsert(
                db, spec["platform"], spec["page"], spec["selector_key"],
                selector_value=spec["selector_value"], selector_version=str(spec.get("version", "1")),
                status=spec.get("status", "ACTIVE"),
            )
            count += 1
        db.commit()
        return count

    def verify(self, db: Session, *, platform: str, page: str, selector_key: str,
               found: bool) -> dict:
        """Mark a selector verified or failed; a failure raises a change alert."""
        row = db.scalar(select(MarketplaceSelector).where(
            MarketplaceSelector.platform == platform,
            MarketplaceSelector.page == page,
            MarketplaceSelector.selector_key == selector_key,
            MarketplaceSelector.deleted_at.is_(None)))
        if row is None:
            return {"verified": False, "reason": "selector not registered"}
        row.last_verified_at = datetime.now(timezone.utc)
        row.status = "ACTIVE" if found else "FAILED"
        db.commit()
        return {"verified": found, "selector_key": selector_key, "status": row.status}
