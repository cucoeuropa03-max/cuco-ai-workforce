"""Contract models for the Cumora client (shared by API / Mock transports)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Channel(BaseModel):
    channel_id: str
    code: str | None = None
    name: str
    description: str | None = None


class Member(BaseModel):
    member_id: str
    name: str
    role: str | None = None


class CaseRoom(BaseModel):
    room_id: str
    room_code: str
    display_name: str
    channel_id: str | None = None


class Activity(BaseModel):
    activity_id: str
    agent_code: str | None = None
    activity_type: str
    summary: str
    case_id: int | None = None


class Discussion(BaseModel):
    thread_id: str
    title: str
    thread_type: str


class Message(BaseModel):
    message_id: str
    content: str
    author: str | None = None


class Notification(BaseModel):
    notification_id: str
    title: str
    message: str
    severity: str = "INFO"


class OperationStatus(BaseModel):
    operation_id: str
    status: str
    error_code: str | None = None
    error_message: str | None = None


class CreateChannelRequest(BaseModel):
    code: str
    name: str
    description: str | None = None


class CreateCaseRoomRequest(BaseModel):
    room_code: str
    display_name: str
    channel_id: str | None = None
    case_number: str | None = None


class PostActivityRequest(BaseModel):
    agent_code: str | None = None
    activity_type: str
    summary: str
    case_id: int | None = None


class PostSystemMessageRequest(BaseModel):
    room_id: str
    content: str
    message_type: str = "SYSTEM"


class CreateThreadRequest(BaseModel):
    room_id: str
    title: str
    thread_type: str


class PostThreadMessageRequest(BaseModel):
    thread_id: str
    content: str
    author: str | None = None


class SendNotificationRequest(BaseModel):
    title: str
    message: str
    severity: str = "INFO"
    recipient: str | None = None


class WebhookEvent(BaseModel):
    event_id: str
    event_type: str
    timestamp: int
    actor: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
