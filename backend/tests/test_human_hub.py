"""Phase 9 Human Interaction Hub tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.integrations.human_channels.exceptions import ChannelUnavailableError
from app.integrations.human_channels.factory import build_all, build_channel
from app.integrations.human_channels.mock import MockChannelProvider
from app.integrations.human_channels.models import ChannelMessage
from app.integrations.human_channels.registry import get_channel_registry
from app.models.approval import Approval
from app.models.case import Case
from app.models.enums import (
    ApprovalStatus,
    ApprovalType,
    CasePriority,
    CaseStatus,
    CaseType,
    ChannelInboundAction,
    DiscussionThreadType,
    HumanChannelCode,
    HumanNotificationCategory,
    NotificationPriority,
    RiskLevel,
    TaskStatus,
)
from app.models.human_user import HumanUser
from app.models.task import Task
from app.repositories.human_hub import (
    ChannelDeliveryRepository,
    ChannelInboundEventRepository,
    HumanNotificationRepository,
    HumanUserRepository,
)
from app.services.errors import GovernanceViolationException
from app.services.human_interaction_hub import (
    ApprovalHub,
    ConversationHub,
    NotificationHub,
    TaskHub,
)


def _make_human(db: Session, code: str = "HUM-1") -> HumanUser:
    user = HumanUser(user_code=code, name="Test Human", email=f"{code}@cuco.local",
                     phone="+34600000000", status="ACTIVE")
    HumanUserRepository().create(db, user)
    db.flush()
    return user


def _make_case(db: Session) -> Case:
    case = Case(case_number="CASE-HH-0001", title="Test case", case_type=CaseType.REFUND,
                risk_level=RiskLevel.L4, status=CaseStatus.NEW, priority=CasePriority.NORMAL)
    db.add(case)
    db.flush()
    return case


def _make_approval(db: Session, *, case_id: int | None = None,
                   risk: RiskLevel = RiskLevel.L2) -> Approval:
    approval = Approval(
        approval_number=f"APR-HH-{uuid4hex()}",
        approval_type=ApprovalType.REFUND_APPROVAL, title="Refund approval",
        status=ApprovalStatus.PENDING, risk_level=risk, priority=CasePriority.NORMAL,
        case_id=case_id, requested_at=datetime.now(timezone.utc), payload={},
    )
    db.add(approval)
    db.flush()
    return approval


def _make_task(db: Session, case_id: int) -> Task:
    task = Task(task_number=f"TSK-HH-{uuid4hex()}", case_id=case_id, title="Review evidence",
                status=TaskStatus.OPEN, priority=CasePriority.NORMAL)
    db.add(task)
    db.flush()
    return task


def uuid4hex() -> str:
    import uuid
    return uuid.uuid4().hex[:8]


# ---------------------------------------------------------------------------
# Channels
# ---------------------------------------------------------------------------

def test_all_channels_mock():
    providers = build_all()
    assert set(providers.keys()) == set(HumanChannelCode)
    for code, provider in providers.items():
        assert provider.health_check().healthy


def test_mock_channel_send_and_fail():
    provider = MockChannelProvider(HumanChannelCode.EMAIL)
    result = provider.send(ChannelMessage(channel="email", to_identity="x@y.z",
                                          subject="s", body="b"))
    assert result.success
    with pytest.raises(ChannelUnavailableError):
        provider.send(ChannelMessage(channel="email", to_identity="x@y.z",
                                     subject="UNAVAILABLE", body="b"))


def test_channel_registry_health():
    healths = get_channel_registry().list_health()
    assert len(healths) == 5
    assert all(h.healthy for h in healths)


# ---------------------------------------------------------------------------
# Notification hub + escalation rules
# ---------------------------------------------------------------------------

def test_escalation_rules_l4_l5():
    hub = NotificationHub()
    assert hub.channels_for(category=HumanNotificationCategory.ESCALATION,
                            risk_level="L4") == ["whatsapp", "teams", "internal"]
    l5 = hub.channels_for(category=HumanNotificationCategory.ESCALATION, risk_level="L5")
    for ch in ("whatsapp", "teams", "dingtalk", "email", "internal"):
        assert ch in l5


def test_default_channels_for_approval():
    hub = NotificationHub()
    assert "email" in hub.channels_for(category=HumanNotificationCategory.APPROVAL)


def test_notify_creates_notification_and_deliveries(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        db.commit()
        notification = NotificationHub().notify(
            db, human_user_id=user.id, category=HumanNotificationCategory.APPROVAL,
            priority=NotificationPriority.HIGH, subject="Approval", body="Review it",
            risk_level="L5",
        )
        deliveries = ChannelDeliveryRepository().list_by_notification(db, notification.id)
        # L5 fans out to whatsapp/teams/dingtalk/email/internal; email+phone set.
        assert len(deliveries) >= 1
        assert all(d.status.value in ("DELIVERED", "SENT", "FAILED") for d in deliveries)


def test_mark_clicked(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        db.commit()
        notification = NotificationHub().notify(
            db, human_user_id=user.id, category=HumanNotificationCategory.TASK,
            priority=NotificationPriority.MEDIUM, subject="T", body="b",
        )
        NotificationHub().mark_clicked(db, notification.id, "internal")
        deliveries = ChannelDeliveryRepository().list_by_notification(db, notification.id)
        assert any(d.status.value == "CLICKED" for d in deliveries)


# ---------------------------------------------------------------------------
# Approval hub
# ---------------------------------------------------------------------------

def test_approval_request_and_approve(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        approval = _make_approval(db, risk=RiskLevel.L2)
        db.commit()
        notification = ApprovalHub().request_approval(db, approval.id, user.id)
        assert notification.approval_id == approval.id

        result = ApprovalHub().handle_action(
            db, approval_id=approval.id, action=ChannelInboundAction.APPROVE,
            human_user_id=user.id, channel_code=HumanChannelCode.EMAIL,
        )
        assert result.status == ApprovalStatus.APPROVED
        events = ChannelInboundEventRepository().list(db)
        assert events and events[0].action == ChannelInboundAction.APPROVE


def test_approval_reject(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        approval = _make_approval(db)
        db.commit()
        result = ApprovalHub().handle_action(
            db, approval_id=approval.id, action=ChannelInboundAction.REJECT,
            human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL,
        )
        assert result.status == ApprovalStatus.REJECTED


def test_approval_escalate_raises_risk(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        approval = _make_approval(db, risk=RiskLevel.L3)
        db.commit()
        result = ApprovalHub().handle_action(
            db, approval_id=approval.id, action=ChannelInboundAction.ESCALATE,
            human_user_id=user.id, channel_code=HumanChannelCode.TEAMS,
        )
        assert result.risk_level == RiskLevel.L4
        assert result.priority == CasePriority.CRITICAL


def test_approval_defer_extends_expiry(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        approval = _make_approval(db)
        approval.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1)
        before = approval.expires_at
        db.commit()
        result = ApprovalHub().handle_action(
            db, approval_id=approval.id, action=ChannelInboundAction.DEFER,
            human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL,
        )
        assert result.expires_at is not None and result.expires_at > before


def test_channel_cannot_bypass_governance(db_engine):
    # A non-human actor can never approve, even if routed through a channel.
    from app.schemas.approval import ApprovalDecision
    from app.services.approval import ApprovalService

    with Session(db_engine) as db:
        approval = _make_approval(db)
        db.commit()
        with pytest.raises(GovernanceViolationException):
            ApprovalService().approve(
                db, approval.id,
                ApprovalDecision(actor_type="agent", comment="bad"),
            )


# ---------------------------------------------------------------------------
# Task hub
# ---------------------------------------------------------------------------

def test_task_actions(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        case = _make_case(db)
        task = _make_task(db, case.id)
        db.commit()

        result = TaskHub().handle_action(
            db, task_id=task.id, action=ChannelInboundAction.TASK_ACCEPT,
            human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL,
        )
        assert result.status == TaskStatus.IN_PROGRESS

        result = TaskHub().handle_action(
            db, task_id=task.id, action=ChannelInboundAction.TASK_COMPLETE,
            human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL,
        )
        assert result.status == TaskStatus.DONE


def test_task_request(db_engine):
    with Session(db_engine) as db:
        user = _make_human(db)
        case = _make_case(db)
        task = _make_task(db, case.id)
        db.commit()
        notification = TaskHub().request_task(db, task.id, user.id)
        assert notification.task_id == task.id


# ---------------------------------------------------------------------------
# Conversation hub
# ---------------------------------------------------------------------------

def test_conversation_thread_and_message(db_engine):
    with Session(db_engine) as db:
        case = _make_case(db)
        db.commit()
        thread = ConversationHub().create_thread(
            db, case_id=case.id, thread_type=DiscussionThreadType.APPROVAL,
            title="Approval discussion",
        )
        message = ConversationHub().post_message(
            db, discussion_id=thread.id, content="Please review",
            author_human_id="HUM-1",
        )
        assert message.discussion_id == thread.id
        assert thread.thread_type == DiscussionThreadType.APPROVAL


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

def test_human_hub_channels_endpoint(client):
    resp = client.get("/api/v1/human-hub/channels")
    assert resp.status_code == 200
    assert len(resp.json()) == 5


def test_human_hub_users_endpoint(client):
    resp = client.post("/api/v1/human-hub/users", json={
        "user_code": "HUM-API", "name": "Api Human", "email": "api@cuco.local",
    })
    assert resp.status_code == 200
    assert resp.json()["user_code"] == "HUM-API"
