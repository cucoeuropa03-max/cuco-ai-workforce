"""Human Interaction Hub API — /api/v1/human-hub/*.

Human channels only notify and carry human decisions back into the Approval /
Task / Workflow engines. No action here executes anything directly.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.integrations.human_channels.registry import get_channel_registry
from app.models.enums import AuthorType, ChannelInboundAction, DiscussionThreadType, HumanRole, MessageType
from app.models.human_user import HumanUser
from app.repositories.human_hub import (
    ChannelInboundEventRepository,
    HumanNotificationRepository,
    HumanUserRepository,
)
from app.schemas.human_hub import (
    ChannelHealthRead,
    ChannelInboundEventRead,
    ConversationCreate,
    ConversationMessageCreate,
    HumanNotificationRead,
    HumanUserCreate,
    HumanUserRead,
    InboundActionRequest,
    RequestTarget,
)
from app.services.human_interaction_hub import ApprovalHub, ConversationHub, NotificationHub, TaskHub

router = APIRouter(prefix="/human-hub", tags=["human-hub"])


# ---- channels ------------------------------------------------------------

@router.get("/channels", response_model=list[ChannelHealthRead])
def list_channels() -> list[ChannelHealthRead]:
    return [ChannelHealthRead(**h.model_dump()) for h in get_channel_registry().list_health()]


# ---- humans --------------------------------------------------------------

@router.get("/users", response_model=list[HumanUserRead])
def list_users(db: Session = Depends(get_db)) -> list[HumanUserRead]:
    return [HumanUserRead.model_validate(u) for u in HumanUserRepository().list(db)]


@router.post("/users", response_model=HumanUserRead)
def create_user(body: HumanUserCreate, db: Session = Depends(get_db)) -> HumanUserRead:
    user = HumanUser(**body.model_dump())
    HumanUserRepository().create(db, user)
    db.commit()
    db.refresh(user)
    return HumanUserRead.model_validate(user)


# ---- notifications -------------------------------------------------------

@router.get("/notifications", response_model=list[HumanNotificationRead])
def list_notifications(db: Session = Depends(get_db)) -> list[HumanNotificationRead]:
    return [HumanNotificationRead.model_validate(n)
            for n in HumanNotificationRepository().list(db)]


@router.post("/notifications/{notification_id}/clicked")
def mark_clicked(notification_id: int, channel_code: str = "internal",
                 db: Session = Depends(get_db)) -> dict:
    NotificationHub().mark_clicked(db, notification_id, channel_code)
    return {"status": "clicked"}


# ---- approval hub --------------------------------------------------------

@router.post("/approvals/{approval_id}/request", response_model=HumanNotificationRead)
def request_approval(approval_id: int, body: RequestTarget,
                     db: Session = Depends(get_db)) -> HumanNotificationRead:
    notification = ApprovalHub().request_approval(db, approval_id, body.human_user_id)
    return HumanNotificationRead.model_validate(notification)


@router.post("/approvals/{approval_id}/action")
def approval_action(approval_id: int, body: InboundActionRequest,
                    db: Session = Depends(get_db)) -> dict:
    ApprovalHub().handle_action(
        db, approval_id=approval_id, action=body.action,
        human_user_id=body.human_user_id, channel_code=body.channel_code,
        comment=body.comment,
    )
    return {"status": "ok", "action": body.action.value}


# ---- task hub ------------------------------------------------------------

@router.post("/tasks/{task_id}/request", response_model=HumanNotificationRead)
def request_task(task_id: int, body: RequestTarget,
                 db: Session = Depends(get_db)) -> HumanNotificationRead:
    notification = TaskHub().request_task(db, task_id, body.human_user_id)
    return HumanNotificationRead.model_validate(notification)


@router.post("/tasks/{task_id}/action")
def task_action(task_id: int, body: InboundActionRequest,
                db: Session = Depends(get_db)) -> dict:
    TaskHub().handle_action(
        db, task_id=task_id, action=body.action,
        human_user_id=body.human_user_id, channel_code=body.channel_code,
        comment=body.comment,
    )
    return {"status": "ok", "action": body.action.value}


# ---- inbound events ------------------------------------------------------

@router.get("/inbound-events", response_model=list[ChannelInboundEventRead])
def list_inbound_events(db: Session = Depends(get_db)) -> list[ChannelInboundEventRead]:
    return [ChannelInboundEventRead.model_validate(e)
            for e in ChannelInboundEventRepository().list(db)]


# ---- conversation hub ----------------------------------------------------

@router.post("/conversations")
def create_conversation(body: ConversationCreate, db: Session = Depends(get_db)) -> dict:
    thread = ConversationHub().create_thread(
        db, case_id=body.case_id,
        thread_type=DiscussionThreadType(body.thread_type),
        title=body.title, created_by=body.created_by,
    )
    return {"id": thread.id, "title": thread.title, "thread_type": thread.thread_type.value}


@router.post("/conversations/{discussion_id}/messages")
def post_conversation_message(discussion_id: int, body: ConversationMessageCreate,
                              db: Session = Depends(get_db)) -> dict:
    message = ConversationHub().post_message(
        db, discussion_id=discussion_id, content=body.content,
        author_type=AuthorType(body.author_type),
        author_human_id=body.author_human_id,
        message_type=MessageType(body.message_type),
    )
    return {"id": message.id, "author_type": message.author_type.value}
