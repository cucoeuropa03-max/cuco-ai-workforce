"""Data models for the Human Interaction Hub channel layer."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import HumanNotificationCategory, NotificationPriority


class ChannelMessage(BaseModel):
    """A single outbound message to one channel identity."""

    channel: str
    to_identity: str  # external id (DingTalk user id, phone, Teams user, email)
    subject: str
    body: str
    priority: NotificationPriority = NotificationPriority.MEDIUM
    category: HumanNotificationCategory = HumanNotificationCategory.ALERT
    action_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChannelSendResult(BaseModel):
    channel: str
    success: bool
    external_message_id: str | None = None
    status: str = "SENT"
    message: str | None = None


class ChannelHealth(BaseModel):
    channel: str
    mode: str
    available: bool
    healthy: bool
    configured: bool = False
    message: str | None = None
