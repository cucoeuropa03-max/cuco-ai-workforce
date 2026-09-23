"""Human Interaction Hub (Phase 9) — Notification / Approval / Task / Conversation.

The four hubs connect the AI workforce to humans over DingTalk, WhatsApp,
Teams, Email and Internal notifications. Core principle: a human channel NEVER
executes an action — it only notifies, and carries a human decision back into
the Approval / Task / Workflow engines. Nothing bypasses the Governance layer.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.integrations.human_channels.exceptions import ChannelError
from app.integrations.human_channels.models import ChannelMessage
from app.integrations.human_channels.registry import ChannelRegistry, get_channel_registry
from app.models.approval import Approval
from app.models.case_discussion import CaseDiscussion, DiscussionMessage
from app.models.channel_delivery import ChannelDelivery
from app.models.channel_inbound_event import ChannelInboundEvent
from app.models.enums import (
    AuthorType,
    CasePriority,
    ChannelDeliveryStatus,
    ChannelInboundAction,
    DiscussionThreadType,
    HumanChannelCode,
    HumanNotificationCategory,
    MessageType,
    NotificationPriority,
    RiskLevel,
    TaskStatus,
)
from app.models.human_notification import HumanNotification
from app.models.human_user import HumanUser
from app.models.task import Task
from app.repositories.approval import ApprovalRepository, SQLAlchemyApprovalRepository
from app.repositories.case_discussion import (
    CaseDiscussionRepository,
    DiscussionMessageRepository,
    SQLAlchemyCaseDiscussionRepository,
    SQLAlchemyDiscussionMessageRepository,
)
from app.repositories.human_hub import (
    ChannelDeliveryRepository,
    ChannelInboundEventRepository,
    HumanChannelIdentityRepository,
    HumanNotificationRepository,
    HumanUserRepository,
)
from app.repositories.task import SQLAlchemyTaskRepository, TaskRepository
from app.schemas.approval import ApprovalDecision
from app.services.approval import ApprovalService
from app.services.audit import AuditService
from app.services.errors import NotFoundError
from app.services.task import TaskService

_RULES_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "config" / "human_channel_rules.yaml"


@lru_cache(maxsize=1)
def _rules() -> dict:
    with open(_RULES_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class NotificationHub:
    """Routes a notification to the right human channels."""

    def __init__(
        self,
        registry: ChannelRegistry | None = None,
        notification_repo: HumanNotificationRepository | None = None,
        delivery_repo: ChannelDeliveryRepository | None = None,
        identity_repo: HumanChannelIdentityRepository | None = None,
        user_repo: HumanUserRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._registry = registry or get_channel_registry()
        self._notifications = notification_repo or HumanNotificationRepository()
        self._deliveries = delivery_repo or ChannelDeliveryRepository()
        self._identities = identity_repo or HumanChannelIdentityRepository()
        self._users = user_repo or HumanUserRepository()
        self._audit = audit_service or AuditService()

    def channels_for(self, *, category: HumanNotificationCategory,
                     risk_level: str | None = None) -> list[str]:
        rules = _rules()
        escalation = rules.get("escalation", {})
        if risk_level and risk_level in escalation:
            return list(escalation[risk_level])
        defaults = rules.get("default_channels", {})
        return list(defaults.get(category.value.lower(), ["internal"]))

    def notify(
        self,
        db: Session,
        *,
        human_user_id: int,
        category: HumanNotificationCategory,
        priority: NotificationPriority,
        subject: str,
        body: str,
        entity_type: str | None = None,
        entity_id: int | None = None,
        case_id: int | None = None,
        approval_id: int | None = None,
        task_id: int | None = None,
        action_url: str | None = None,
        risk_level: str | None = None,
    ) -> HumanNotification:
        user = self._users.get(db, human_user_id)
        if user is None:
            raise NotFoundError("HumanUser", human_user_id)

        notification = self._notifications.create(db, HumanNotification(
            notification_code=f"HN-{uuid.uuid4().hex[:12]}",
            human_user_id=human_user_id,
            category=category,
            priority=priority,
            subject=subject,
            body=body,
            entity_type=entity_type,
            entity_id=entity_id,
            case_id=case_id,
            approval_id=approval_id,
            task_id=task_id,
            action_url=action_url,
            status="SENT",
        ))

        channels = self.channels_for(category=category, risk_level=risk_level)
        identities = self._identities.list_by_user(db, human_user_id)
        by_channel = {i.channel_code.value: i for i in identities if i.enabled}

        for channel_code in channels:
            code = self._coerce_channel(channel_code)
            if code is None:
                continue
            external = self._resolve_identity(user, by_channel, code)
            if external is None:
                continue
            self._deliver(db, notification, code, external, category, priority,
                          subject, body, action_url)

        self._audit.record(db, entity_type="human_notification", entity_id=notification.id,
                           action="HUMAN_NOTIFICATION_SENT",
                           after={"category": category.value, "priority": priority.value,
                                  "channels": channels})
        db.commit()
        db.refresh(notification)
        return notification

    def mark_clicked(self, db: Session, notification_id: int, channel_code: str) -> None:
        notification = self._notifications.get(db, notification_id)
        if notification is None:
            raise NotFoundError("HumanNotification", notification_id)
        for delivery in self._deliveries.list_by_notification(db, notification_id):
            if delivery.channel_code.value == channel_code and delivery.status != ChannelDeliveryStatus.CLICKED:
                delivery.status = ChannelDeliveryStatus.CLICKED
                delivery.clicked_at = datetime.now(timezone.utc)
                self._deliveries.update(db, delivery)
        notification.status = "READ"
        self._audit.record(db, entity_type="human_notification", entity_id=notification_id,
                           action="HUMAN_NOTIFICATION_CLICKED", after={"channel": channel_code})
        db.commit()

    # -- internals ----------------------------------------------------------

    def _deliver(self, db, notification, code, external, category, priority,
                 subject, body, action_url) -> None:
        delivery = self._deliveries.create(db, ChannelDelivery(
            notification_id=notification.id,
            channel_code=code,
            channel_identity=external,
            status=ChannelDeliveryStatus.PENDING,
        ))
        provider = self._registry.get(code)
        if provider is None:
            delivery.status = ChannelDeliveryStatus.FAILED
            delivery.error_code = "CHANNEL_NOT_CONFIGURED"
            self._deliveries.update(db, delivery)
            return
        try:
            result = provider.send(ChannelMessage(
                channel=code.value, to_identity=external, subject=subject, body=body,
                priority=priority, category=category, action_url=action_url,
            ))
            delivery.status = ChannelDeliveryStatus(result.status) if result.status else ChannelDeliveryStatus.SENT
            delivery.external_message_id = result.external_message_id
            delivery.sent_at = datetime.now(timezone.utc)
            if not result.success:
                delivery.status = ChannelDeliveryStatus.FAILED
                delivery.error_message = result.message
        except ChannelError as exc:
            delivery.status = ChannelDeliveryStatus.FAILED
            delivery.error_code = type(exc).__name__
            delivery.error_message = str(exc)
        self._deliveries.update(db, delivery)

    @staticmethod
    def _coerce_channel(channel_code: str) -> HumanChannelCode | None:
        try:
            return HumanChannelCode(channel_code)
        except ValueError:
            return None

    @staticmethod
    def _resolve_identity(user: HumanUser, by_channel: dict, code: HumanChannelCode) -> str | None:
        identity = by_channel.get(code.value)
        if identity is not None:
            return identity.external_identity
        if code == HumanChannelCode.EMAIL:
            return user.email
        if code == HumanChannelCode.WHATSAPP:
            return user.phone
        if code == HumanChannelCode.INTERNAL:
            return user.user_code
        return None


class ApprovalHub:
    """Sends approval requests to humans and routes decisions back to the Approval engine."""

    def __init__(
        self,
        approvals: ApprovalService | None = None,
        approval_repo: ApprovalRepository | None = None,
        notifications: NotificationHub | None = None,
        users: HumanUserRepository | None = None,
        inbound: ChannelInboundEventRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._approvals = approvals or ApprovalService()
        self._approval_repo = approval_repo or SQLAlchemyApprovalRepository()
        self._notifications = notifications or NotificationHub()
        self._users = users or HumanUserRepository()
        self._inbound = inbound or ChannelInboundEventRepository()
        self._audit = audit_service or AuditService()

    def request_approval(self, db: Session, approval_id: int, human_user_id: int) -> HumanNotification:
        approval = self._approval_repo.get(db, approval_id)
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        priority = self._priority_for(approval.risk_level)
        return self._notifications.notify(
            db, human_user_id=human_user_id, category=HumanNotificationCategory.APPROVAL,
            priority=priority, subject=f"Approval requested: {approval.title}",
            body=f"Review approval {approval.approval_number} ({approval.approval_type.value}).",
            entity_type="approval", entity_id=approval.id, case_id=approval.case_id,
            approval_id=approval.id, risk_level=approval.risk_level.value,
        )

    def handle_action(
        self, db: Session, *, approval_id: int, action: ChannelInboundAction,
        human_user_id: int, channel_code: HumanChannelCode, comment: str | None = None,
    ) -> Approval:
        user = self._users.get(db, human_user_id)
        if user is None:
            raise NotFoundError("HumanUser", human_user_id)

        self._inbound.create(db, ChannelInboundEvent(
            event_id=uuid.uuid4().hex, channel_code=channel_code, action=action,
            human_user_id=human_user_id, entity_type="approval", entity_id=approval_id,
            payload={"comment": comment}, received_at=datetime.now(timezone.utc),
        ))

        decision = ApprovalDecision(actor_type="human", comment=comment, reviewer=user.user_code)
        if action == ChannelInboundAction.APPROVE:
            result = self._approvals.approve(db, approval_id, decision)
        elif action == ChannelInboundAction.REJECT:
            result = self._approvals.reject(db, approval_id, decision)
        elif action == ChannelInboundAction.NEED_INFO:
            result = self._approvals.need_info(db, approval_id, decision)
        elif action == ChannelInboundAction.DEFER:
            result = self._defer(db, approval_id)
        elif action == ChannelInboundAction.ESCALATE:
            result = self._escalate(db, approval_id, user.user_code)
        else:
            raise ValueError(f"unsupported approval action: {action.value}")
        db.commit()
        return result

    def _defer(self, db: Session, approval_id: int) -> Approval:
        approval = self._approval_repo.get(db, approval_id)
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        approval.expires_at = (approval.expires_at or datetime.now(timezone.utc)) + timedelta(hours=48)
        self._approval_repo.update(db, approval)
        self._audit.record(db, entity_type="approval", entity_id=approval.id,
                           action="APPROVAL_DEFERRED", after={"expires_at": str(approval.expires_at)})
        return approval

    def _escalate(self, db: Session, approval_id: int, reviewer: str) -> Approval:
        approval = self._approval_repo.get(db, approval_id)
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        if approval.risk_level != RiskLevel.L5:
            order = [RiskLevel.L1, RiskLevel.L2, RiskLevel.L3, RiskLevel.L4, RiskLevel.L5]
            approval.risk_level = order[min(order.index(approval.risk_level) + 1, len(order) - 1)]
        approval.priority = CasePriority.CRITICAL
        approval.assigned_reviewer = reviewer
        self._approval_repo.update(db, approval)
        self._audit.record(db, entity_type="approval", entity_id=approval.id,
                           action="APPROVAL_ESCALATED",
                           after={"risk_level": approval.risk_level.value,
                                  "priority": approval.priority.value})
        return approval

    @staticmethod
    def _priority_for(risk_level: RiskLevel) -> NotificationPriority:
        if risk_level in (RiskLevel.L4, RiskLevel.L5):
            return NotificationPriority.CRITICAL
        if risk_level == RiskLevel.L3:
            return NotificationPriority.HIGH
        return NotificationPriority.MEDIUM


class TaskHub:
    """Sends task requests to humans and routes responses back to the Task engine."""

    def __init__(
        self,
        tasks: TaskService | None = None,
        task_repo: TaskRepository | None = None,
        notifications: NotificationHub | None = None,
        users: HumanUserRepository | None = None,
        inbound: ChannelInboundEventRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._tasks = tasks or TaskService()
        self._task_repo = task_repo or SQLAlchemyTaskRepository()
        self._notifications = notifications or NotificationHub()
        self._users = users or HumanUserRepository()
        self._inbound = inbound or ChannelInboundEventRepository()
        self._audit = audit_service or AuditService()

    def request_task(self, db: Session, task_id: int, human_user_id: int) -> HumanNotification:
        task = self._task_repo.get(db, task_id)
        if task is None:
            raise NotFoundError("Task", task_id)
        return self._notifications.notify(
            db, human_user_id=human_user_id, category=HumanNotificationCategory.TASK,
            priority=NotificationPriority.MEDIUM, subject=f"Task: {task.title}",
            body=f"Review task {task.task_number}.", entity_type="task",
            entity_id=task.id, case_id=task.case_id, task_id=task.id,
        )

    def handle_action(
        self, db: Session, *, task_id: int, action: ChannelInboundAction,
        human_user_id: int, channel_code: HumanChannelCode, comment: str | None = None,
    ) -> Task:
        user = self._users.get(db, human_user_id)
        if user is None:
            raise NotFoundError("HumanUser", human_user_id)

        self._inbound.create(db, ChannelInboundEvent(
            event_id=uuid.uuid4().hex, channel_code=channel_code, action=action,
            human_user_id=human_user_id, entity_type="task", entity_id=task_id,
            payload={"comment": comment}, received_at=datetime.now(timezone.utc),
        ))

        task = self._task_repo.get(db, task_id)
        if task is None:
            raise NotFoundError("Task", task_id)

        if action == ChannelInboundAction.TASK_COMPLETE:
            task.status = TaskStatus.DONE
            task.completed_at = datetime.now(timezone.utc)
        elif action == ChannelInboundAction.TASK_ACCEPT:
            task.status = TaskStatus.IN_PROGRESS
        elif action == ChannelInboundAction.TASK_REJECT:
            task.status = TaskStatus.CANCELLED
        elif action == ChannelInboundAction.TASK_CLARIFY:
            task.status = TaskStatus.WAITING
        else:
            raise ValueError(f"unsupported task action: {action.value}")

        self._task_repo.update(db, task)
        self._audit.record(db, entity_type="task", entity_id=task.id,
                           action=f"TASK_{action.value}",
                           after={"status": task.status.value, "comment": comment,
                                  "human_user": user.user_code})
        db.commit()
        db.refresh(task)
        return task


class ConversationHub:
    """Stores approval / task / knowledge / escalation discussions."""

    def __init__(
        self,
        discussion_repo: CaseDiscussionRepository | None = None,
        message_repo: DiscussionMessageRepository | None = None,
    ) -> None:
        self._discussions = discussion_repo or SQLAlchemyCaseDiscussionRepository()
        self._messages = message_repo or SQLAlchemyDiscussionMessageRepository()

    def create_thread(self, db: Session, *, case_id: int, thread_type: DiscussionThreadType,
                      title: str, created_by: str | None = None) -> CaseDiscussion:
        thread = self._discussions.create(db, CaseDiscussion(
            case_id=case_id, thread_type=thread_type, title=title,
            created_by=created_by, status="ACTIVE",
        ))
        db.commit()
        return thread

    def post_message(self, db: Session, *, discussion_id: int, content: str,
                     author_type: AuthorType = AuthorType.HUMAN,
                     author_human_id: str | None = None,
                     message_type: MessageType = MessageType.COMMENT) -> DiscussionMessage:
        message = self._messages.create(db, DiscussionMessage(
            discussion_id=discussion_id, author_type=author_type,
            author_human_id=author_human_id, message_type=message_type, content=content,
        ))
        db.commit()
        return message
