"""Agent Office API — /api/v1/agent-office."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import AuthorType, MessageType
from app.services.agent_office_service import AgentOfficeService
from app.services.notification_service import NotificationService
from app.services.search_service import AgentOfficeSearchService

router = APIRouter(prefix="/agent-office", tags=["agent-office"])


@router.get("/rooms")
def list_rooms(db: Session = Depends(get_db), case_id: int | None = None, status: str | None = None,
               sync_status: str | None = None, skip: int = 0, limit: int = Query(default=50, le=200)) -> dict:
    items, total = AgentOfficeService().list_rooms(db, case_id=case_id, status=status, sync_status=sync_status, skip=skip, limit=limit)
    return {"items": items, "total": total}


@router.get("/rooms/{room_id}")
def get_room(room_id: int, db: Session = Depends(get_db)) -> dict:
    return AgentOfficeService().get_room(db, room_id)


@router.post("/rooms/{room_id}/sync")
def sync_room(room_id: int, db: Session = Depends(get_db)) -> dict:
    room = AgentOfficeService().get_room(db, room_id)
    return {"room_id": room.id, "room_code": room.room_code, "sync_status": room.sync_status.value}


@router.post("/rooms/{room_id}/archive")
def archive_room(room_id: int, db: Session = Depends(get_db)) -> dict:
    room = AgentOfficeService().archive_room(db, room_id)
    return {"room_id": room.id, "status": room.status.value}


@router.get("/rooms/{room_id}/threads")
def room_threads(room_id: int, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": t.id, "title": t.title, "thread_type": t.thread_type.value} for t in AgentOfficeService().list_threads(db, room_id)]


@router.post("/rooms/{room_id}/threads")
def create_thread(room_id: int, payload: dict, db: Session = Depends(get_db)) -> dict:
    room = AgentOfficeService().get_room(db, room_id)
    thread = AgentOfficeService().create_thread(db, room.case_id, payload.get("thread_type", "CASE_ANALYSIS"), payload.get("title", "Thread"))
    return {"id": thread.id, "title": thread.title}


@router.post("/threads/{thread_id}/messages")
def post_message(thread_id: int, payload: dict, db: Session = Depends(get_db)) -> dict:
    msg = AgentOfficeService().post_message(
        db, thread_id, author_type=AuthorType(payload.get("author_type", "HUMAN")),
        content=payload.get("content", ""), message_type=MessageType(payload.get("message_type", "COMMENT")))
    return {"id": msg.id, "content": msg.content}


@router.get("/activities")
def activities(db: Session = Depends(get_db), skip: int = 0, limit: int = Query(default=50, le=200)) -> dict:
    from app.services.dashboard_service import DashboardQueryService  # noqa: F401
    from app.repositories.agent_activity import SQLAlchemyAgentActivityRepository
    items, total = SQLAlchemyAgentActivityRepository().list(db, skip=skip, limit=limit, agent_id=None, case_id=None)
    return {"items": items, "total": total}


@router.get("/notifications")
def notifications(db: Session = Depends(get_db), recipient_agent_id: int | None = None, skip: int = 0, limit: int = Query(default=50, le=200)) -> dict:
    items, total = NotificationService().list(db, recipient_agent_id=recipient_agent_id, skip=skip, limit=limit)
    return {"items": items, "total": total}


@router.get("/search")
def search(query: str, db: Session = Depends(get_db), agent_code: str | None = None) -> list[dict]:
    return AgentOfficeSearchService().search(db, query, agent_code)
