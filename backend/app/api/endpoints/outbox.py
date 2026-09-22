"""Integration outbox API — /api/v1/integration-outbox."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import OutboxStatus
from app.repositories.integration_outbox_event import SQLAlchemyOutboxEventRepository
from app.services.outbox_engine import OutboxEngine

router = APIRouter(prefix="/integration-outbox", tags=["integration-outbox"])


@router.get("")
def list_events(db: Session = Depends(get_db), status: OutboxStatus | None = None,
                skip: int = 0, limit: int = Query(default=50, le=200)) -> dict:
    items, total = SQLAlchemyOutboxEventRepository().list(db, skip=skip, limit=limit, status=status)
    return {"items": items, "total": total}


@router.post("/{event_id}/retry")
def retry_event(event_id: int, db: Session = Depends(get_db)) -> dict:
    event = OutboxEngine().retry(db, event_id)
    return {"id": event.id, "event_id": event.event_id, "status": event.status.value}


@router.post("/{event_id}/cancel")
def cancel_event(event_id: int, db: Session = Depends(get_db)) -> dict:
    event = OutboxEngine().cancel(db, event_id)
    return {"id": event.id, "event_id": event.event_id, "status": event.status.value}
