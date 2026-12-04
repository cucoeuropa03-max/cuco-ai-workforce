"""Customer-service workbench API — /api/v1/cs/*.

Only the customer-service module is exposed on agent.tiojose.es. Every reply is
drafted by the platform, sent by a human from the marketplace seller backend,
and only then synced to WeKnora.
"""
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.integrations.weknora.factory import get_weknora_client
from app.models.cs import CsConversation
from app.services.customer_service_service import CustomerServiceService

router = APIRouter(prefix="/cs", tags=["customer-service"])


class ConversationCreate(BaseModel):
    platform: str = Field(..., examples=["MIRAVIA", "ALIEXPRESS"])
    customer_name: str
    message: str
    language: str = "es"
    order_reference: str | None = None
    customer_reference: str | None = None
    intent: str | None = None
    assigned_to: str | None = None


class ConversationUpdate(BaseModel):
    status: str | None = None
    intent: str | None = None
    assigned_to: str | None = None


class ReplySent(BaseModel):
    final_text: str
    sent_by: str = "staff"
    reply_id: int | None = None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _reply_dict(reply) -> dict | None:
    if reply is None:
        return None
    return {
        "id": reply.id,
        "draft_text": reply.draft_text,
        "final_text": reply.final_text,
        "knowledge_hits": reply.knowledge_hits or [],
        "model_id": reply.model_id,
        "sent_at": _iso(reply.sent_at),
        "sent_by": reply.sent_by,
        "kb_sync_status": reply.kb_sync_status,
        "kb_document_id": reply.kb_document_id,
        "kb_error": reply.kb_error,
        "created_at": _iso(reply.created_at),
    }


def _conversation_dict(conversation: CsConversation, with_replies: bool = False) -> dict:
    replies = sorted(conversation.replies or [], key=lambda r: r.created_at)
    payload = {
        "id": conversation.id,
        "platform": conversation.platform,
        "customer_name": conversation.customer_name,
        "customer_reference": conversation.customer_reference,
        "order_reference": conversation.order_reference,
        "language": conversation.language,
        "intent": conversation.intent,
        "message": conversation.message,
        "status": conversation.status,
        "assigned_to": conversation.assigned_to,
        "last_activity_at": _iso(conversation.last_activity_at),
        "created_at": _iso(conversation.created_at),
        "latest_reply": _reply_dict(replies[-1]) if replies else None,
    }
    if with_replies:
        payload["replies"] = [_reply_dict(r) for r in replies]
    return payload


@router.get("/status")
def status() -> dict:
    client = get_weknora_client()
    health = client.health_check()
    return {
        "module": "customer_service",
        "llm_provider": settings.LLM_DEFAULT_PROVIDER,
        "llm_mode": settings.LLM_MODE,
        "weknora": {
            "mode": health.mode,
            "available": health.available,
            "healthy": health.healthy,
            "knowledge_base_id": settings.WEKNORA_KB_ID,
            "write_enabled": settings.WEKNORA_ENABLE_WRITE,
            "auto_sync_replies": settings.WEKNORA_AUTO_SYNC_REPLIES,
        },
        "seller_centers": {
            "MIRAVIA": settings.MIRAVIA_SELLER_URL,
            "ALIEXPRESS": settings.ALIEXPRESS_SELLER_URL,
        },
    }


@router.get("/conversations")
def list_conversations(
    status: str | None = None,
    platform: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    rows = CustomerServiceService().list_conversations(
        db, status=status, platform=platform, search=search
    )
    return {"items": [_conversation_dict(r) for r in rows], "total": len(rows)}


@router.post("/conversations", status_code=201)
def create_conversation(body: ConversationCreate, db: Session = Depends(get_db)) -> dict:
    conversation = CustomerServiceService().create_conversation(db, **body.model_dump())
    return _conversation_dict(conversation, with_replies=True)


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int, db: Session = Depends(get_db)) -> dict:
    conversation = CustomerServiceService().get_conversation(db, conversation_id)
    return _conversation_dict(conversation, with_replies=True)


@router.patch("/conversations/{conversation_id}")
def update_conversation(
    conversation_id: int, body: ConversationUpdate, db: Session = Depends(get_db)
) -> dict:
    conversation = CustomerServiceService().update_conversation(
        db, conversation_id, status=body.status, intent=body.intent,
        assigned_to=body.assigned_to,
    )
    return _conversation_dict(conversation, with_replies=True)


@router.post("/conversations/{conversation_id}/draft")
def draft_reply(conversation_id: int, db: Session = Depends(get_db)) -> dict:
    service = CustomerServiceService()
    reply = service.draft_reply(db, conversation_id)
    conversation = service.get_conversation(db, conversation_id)
    return {
        "conversation": _conversation_dict(conversation, with_replies=True),
        "reply": _reply_dict(reply),
        "knowledge_used": len(reply.knowledge_hits or []),
    }


@router.post("/conversations/{conversation_id}/sent")
def record_sent(
    conversation_id: int, body: ReplySent, db: Session = Depends(get_db)
) -> dict:
    service = CustomerServiceService()
    reply = service.record_sent(
        db,
        conversation_id,
        final_text=body.final_text,
        sent_by=body.sent_by,
        reply_id=body.reply_id,
    )
    return {
        "conversation": _conversation_dict(
            service.get_conversation(db, conversation_id), with_replies=True
        ),
        "reply": _reply_dict(reply),
    }


@router.post("/replies/{reply_id}/sync")
def sync_reply(reply_id: int, db: Session = Depends(get_db)) -> dict:
    reply = CustomerServiceService().sync_reply(db, reply_id)
    return _reply_dict(reply) or {}


@router.get("/metrics")
def metrics(db: Session = Depends(get_db)) -> dict:
    return CustomerServiceService().metrics(db)
