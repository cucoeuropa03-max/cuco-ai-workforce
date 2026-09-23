"""Pydantic schemas for the Phase 9 Human Interaction Hub API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    ChannelDeliveryStatus,
    ChannelInboundAction,
    HumanChannelCode,
    HumanNotificationCategory,
    HumanRole,
    NotificationPriority,
)


class HumanUserCreate(BaseModel):
    user_code: str
    name: str
    email: str | None = None
    phone: str | None = None
    role: HumanRole = HumanRole.OPERATOR
    notification_preferences: dict | None = None
    approval_rights: dict | None = None
    knowledge_rights: dict | None = None
    timezone: str | None = None


class HumanUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_code: str
    name: str
    email: str | None
    phone: str | None
    role: HumanRole
    status: str
    notification_preferences: dict | None
    approval_rights: dict | None
    knowledge_rights: dict | None
    timezone: str | None


class ChannelHealthRead(BaseModel):
    channel: str
    mode: str
    available: bool
    healthy: bool
    configured: bool
    message: str | None = None


class HumanNotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    notification_code: str
    human_user_id: int
    category: HumanNotificationCategory
    priority: NotificationPriority
    subject: str
    body: str
    entity_type: str | None
    entity_id: int | None
    case_id: int | None
    approval_id: int | None
    task_id: int | None
    status: str
    action_url: str | None
    created_at: datetime


class ChannelDeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    notification_id: int
    channel_code: HumanChannelCode
    channel_identity: str
    status: ChannelDeliveryStatus
    external_message_id: str | None
    sent_at: datetime | None
    clicked_at: datetime | None


class ChannelInboundEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    channel_code: HumanChannelCode
    action: ChannelInboundAction
    human_user_id: int | None
    entity_type: str | None
    entity_id: int | None
    received_at: datetime
    status: str


class RequestTarget(BaseModel):
    human_user_id: int


class InboundActionRequest(BaseModel):
    action: ChannelInboundAction
    human_user_id: int
    channel_code: HumanChannelCode = HumanChannelCode.INTERNAL
    comment: str | None = None


class ConversationCreate(BaseModel):
    case_id: int
    thread_type: str = "APPROVAL"
    title: str
    created_by: str | None = None


class ConversationMessageCreate(BaseModel):
    content: str = Field(min_length=1)
    author_type: str = "HUMAN"
    author_human_id: str | None = None
    message_type: str = "COMMENT"
