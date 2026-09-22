"""Mock Cumora client — fixed, repeatable, DEMO-ONLY results."""
from __future__ import annotations

from app.integrations.cumora.base_client import CumoraClient
from app.integrations.cumora.health import HealthStatus
from app.integrations.cumora.models import (
    Activity,
    CaseRoom,
    Channel,
    CreateCaseRoomRequest,
    CreateChannelRequest,
    CreateThreadRequest,
    Discussion,
    Member,
    Message,
    Notification,
    OperationStatus,
    PostActivityRequest,
    PostSystemMessageRequest,
    PostThreadMessageRequest,
    SendNotificationRequest,
)

_DEMO = "DEMO — NOT PRODUCTION DATA"

_CHANNELS = [
    ("ai-coo", "AI COO"), ("return-agent", "Return Agent"), ("refund-agent", "Refund Agent"),
    ("dispute-agent", "Dispute Agent"), ("knowledge-review", "Knowledge Review"),
    ("workflow-monitor", "Workflow Monitor"), ("approval-monitor", "Approval Monitor"),
]


class MockCumoraClient(CumoraClient):
    def __init__(self) -> None:
        self._counter = 0

    def health_check(self) -> HealthStatus:
        return HealthStatus(mode="MOCK", available=True, healthy=True, message=_DEMO)

    def get_workspace(self) -> dict:
        return {"workspace_id": "MOCK-WORKSPACE", "name": _DEMO}

    def list_channels(self) -> list[Channel]:
        return [Channel(channel_id=code, code=code, name=name, description=_DEMO) for code, name in _CHANNELS]

    def get_channel(self, channel_id: str) -> Channel:
        for code, name in _CHANNELS:
            if code == channel_id:
                return Channel(channel_id=code, code=code, name=name, description=_DEMO)
        raise ValueError(f"channel not found: {channel_id}")

    def _next(self) -> str:
        self._counter += 1
        return f"mock-{self._counter}"

    def create_channel(self, request: CreateChannelRequest) -> Channel:
        return Channel(channel_id=self._next(), code=request.code, name=request.name, description=request.description)

    def update_channel(self, channel_id: str, request: CreateChannelRequest) -> Channel:
        return Channel(channel_id=channel_id, code=request.code, name=request.name, description=request.description)

    def archive_channel(self, channel_id: str) -> None:
        return None

    def list_members(self) -> list[Member]:
        return [
            Member(member_id="AGT-COO", name="AI COO", role="agent"),
            Member(member_id="AGT-RET", name="Return Agent", role="agent"),
            Member(member_id="AGT-RFD", name="Refund Agent", role="agent"),
            Member(member_id="AGT-DSP", name="Dispute Agent", role="agent"),
        ]

    def get_member(self, member_id: str) -> Member:
        for m in self.list_members():
            if m.member_id == member_id:
                return m
        raise ValueError(f"member not found: {member_id}")

    def create_case_room(self, request: CreateCaseRoomRequest) -> CaseRoom:
        return CaseRoom(room_id=self._next(), room_code=request.room_code, display_name=request.display_name, channel_id=request.channel_id)

    def update_case_room(self, room_id: str, request: CreateCaseRoomRequest) -> CaseRoom:
        return CaseRoom(room_id=room_id, room_code=request.room_code, display_name=request.display_name, channel_id=request.channel_id)

    def archive_case_room(self, room_id: str) -> None:
        return None

    def post_activity(self, request: PostActivityRequest) -> Activity:
        return Activity(activity_id=self._next(), agent_code=request.agent_code, activity_type=request.activity_type, summary=request.summary, case_id=request.case_id)

    def post_system_message(self, request: PostSystemMessageRequest) -> Message:
        return Message(message_id=self._next(), content=request.content, author="system")

    def create_thread(self, request: CreateThreadRequest) -> Discussion:
        return Discussion(thread_id=self._next(), title=request.title, thread_type=request.thread_type)

    def post_thread_message(self, request: PostThreadMessageRequest) -> Message:
        return Message(message_id=self._next(), content=request.content, author=request.author)

    def list_room_messages(self, room_id: str) -> list[Message]:
        return [Message(message_id="msg-1", content=_DEMO, author="system")]

    def list_room_threads(self, room_id: str) -> list[Discussion]:
        return [Discussion(thread_id="th-1", title=_DEMO, thread_type="CASE_ANALYSIS")]

    def send_notification(self, request: SendNotificationRequest) -> Notification:
        return Notification(notification_id=self._next(), title=request.title, message=request.message, severity=request.severity)

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        return OperationStatus(operation_id=operation_id, status="SUCCEEDED")
