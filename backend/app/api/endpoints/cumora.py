"""Cumora integration API — /api/v1/integrations/cumora."""
import time

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.integrations.cumora.exceptions import WebhookSignatureError
from app.integrations.cumora.webhook import verify_signature, verify_timestamp
from app.models.cumora_webhook_event import CumoraWebhookEvent
from app.repositories.cumora_webhook_event import (
    CumoraWebhookEventRepository,
    SQLAlchemyCumoraWebhookEventRepository,
)
from app.services.agent_office_service import AgentOfficeService
from app.services.audit import AuditService

router = APIRouter(prefix="/integrations/cumora", tags=["cumora"])


@router.get("/health")
def health() -> dict:
    return AgentOfficeService().health()


@router.get("/channels")
def channels() -> list[dict]:
    return AgentOfficeService().list_channels()


@router.post("/channels/sync")
def sync_channels(db: Session = Depends(get_db)) -> list[dict]:
    mappings = AgentOfficeService().ensure_channel_mappings(db)
    return [{"channel_code": m.channel_code, "sync_status": m.sync_status.value} for m in mappings]


@router.post("/webhook")
async def webhook(request: Request, db: Session = Depends(get_db),
                  x_cumora_signature: str = Header(default="")) -> dict:
    if not settings.CUMORA_WEBHOOK_ENABLED:
        return {"status": "webhook_disabled"}
    body = await request.body()
    if not verify_signature(body, x_cumora_signature, settings.CUMORA_WEBHOOK_SECRET):
        AuditService().record(db, entity_type="cumora_webhook", entity_id=0,
                              action="CUMORA_WEBHOOK_REJECTED", after={"reason": "bad_signature"})
        db.commit()
        raise WebhookSignatureError("invalid signature")

    try:
        data = await request.json()
    except Exception:  # noqa: BLE001
        data = {}
    event_id = data.get("event_id")
    ts = int(data.get("timestamp", 0))
    if not verify_timestamp(ts, int(time.time())):
        AuditService().record(db, entity_type="cumora_webhook", entity_id=0,
                              action="CUMORA_WEBHOOK_REJECTED", after={"reason": "stale"})
        db.commit()
        raise WebhookSignatureError("stale timestamp")

    repo: CumoraWebhookEventRepository = SQLAlchemyCumoraWebhookEventRepository()
    if event_id and repo.get_by_event_id(db, event_id) is not None:
        return {"status": "duplicate", "event_id": event_id}  # idempotent

    repo.create(db, CumoraWebhookEvent(
        event_id=event_id or "", event_type=data.get("event_type", "unknown"),
        timestamp=ts, actor=data.get("actor"), payload=data.get("payload"),
        status="RECEIVED",
    ))
    AuditService().record(db, entity_type="cumora_webhook", entity_id=0,
                          action="CUMORA_WEBHOOK_RECEIVED", after={"event_id": event_id})
    db.commit()
    # Webhooks never mutate business state directly; they are routed to a
    # command service with governance validation (out of scope in MOCK mode).
    return {"status": "received", "event_id": event_id}
