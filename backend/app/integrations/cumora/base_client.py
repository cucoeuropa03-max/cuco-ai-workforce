"""Cumora client abstraction (Mock / API transports implement one interface)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.integrations.cumora.exceptions import UnsupportedOperationError, CumoraUnavailableError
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


class CumoraClient(ABC):
    """Interface every Cumora transport implements."""

    @abstractmethod
    def health_check(self) -> HealthStatus: ...

    @abstractmethod
    def get_workspace(self) -> dict: ...

    @abstractmethod
    def list_channels(self) -> list[Channel]: ...

    @abstractmethod
    def get_channel(self, channel_id: str) -> Channel: ...

    @abstractmethod
    def create_channel(self, request: CreateChannelRequest) -> Channel: ...

    @abstractmethod
    def update_channel(self, channel_id: str, request: CreateChannelRequest) -> Channel: ...

    @abstractmethod
    def archive_channel(self, channel_id: str) -> None: ...

    @abstractmethod
    def list_members(self) -> list[Member]: ...

    @abstractmethod
    def get_member(self, member_id: str) -> Member: ...

    @abstractmethod
    def create_case_room(self, request: CreateCaseRoomRequest) -> CaseRoom: ...

    @abstractmethod
    def update_case_room(self, room_id: str, request: CreateCaseRoomRequest) -> CaseRoom: ...

    @abstractmethod
    def archive_case_room(self, room_id: str) -> None: ...

    @abstractmethod
    def post_activity(self, request: PostActivityRequest) -> Activity: ...

    @abstractmethod
    def post_system_message(self, request: PostSystemMessageRequest) -> Message: ...

    @abstractmethod
    def create_thread(self, request: CreateThreadRequest) -> Discussion: ...

    @abstractmethod
    def post_thread_message(self, request: PostThreadMessageRequest) -> Message: ...

    @abstractmethod
    def list_room_messages(self, room_id: str) -> list[Message]: ...

    @abstractmethod
    def list_room_threads(self, room_id: str) -> list[Discussion]: ...

    @abstractmethod
    def send_notification(self, request: SendNotificationRequest) -> Notification: ...

    @abstractmethod
    def get_operation_status(self, operation_id: str) -> OperationStatus: ...


class DisabledCumoraClient(CumoraClient):
    """Used when CUMORA_MODE=DISABLED; every capability reports unavailable."""

    def health_check(self) -> HealthStatus:
        return HealthStatus(mode="DISABLED", available=False, healthy=True, message="Cumora is disabled")

    def _disabled(self):
        raise CumoraUnavailableError("Cumora is disabled")

    def get_workspace(self) -> dict:
        self._disabled()

    def list_channels(self) -> list[Channel]:
        self._disabled()

    def get_channel(self, channel_id: str) -> Channel:
        self._disabled()

    def create_channel(self, request: CreateChannelRequest) -> Channel:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def update_channel(self, channel_id: str, request: CreateChannelRequest) -> Channel:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def archive_channel(self, channel_id: str) -> None:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def list_members(self) -> list[Member]:
        self._disabled()

    def get_member(self, member_id: str) -> Member:
        self._disabled()

    def create_case_room(self, request: CreateCaseRoomRequest) -> CaseRoom:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def update_case_room(self, room_id: str, request: CreateCaseRoomRequest) -> CaseRoom:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def archive_case_room(self, room_id: str) -> None:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def post_activity(self, request: PostActivityRequest) -> Activity:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def post_system_message(self, request: PostSystemMessageRequest) -> Message:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def create_thread(self, request: CreateThreadRequest) -> Discussion:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def post_thread_message(self, request: PostThreadMessageRequest) -> Message:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def list_room_messages(self, room_id: str) -> list[Message]:
        self._disabled()

    def list_room_threads(self, room_id: str) -> list[Discussion]:
        self._disabled()

    def send_notification(self, request: SendNotificationRequest) -> Notification:
        raise UnsupportedOperationError("Cumora writes are disabled")

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        raise UnsupportedOperationError("Cumora writes are disabled")
