"""HTTP transport for a real Cumora deployment (LOCAL / REMOTE).

The real Cumora API contract was not available at build time. This client
implements a clearly-marked ASSUMED contract and raises CumoraContractError on
any mismatch — it never fakes success. Verify against the deployed Cumora
version before production use.
"""
from __future__ import annotations

import time

import httpx

from app.integrations.cumora.base_client import CumoraClient
from app.integrations.cumora.exceptions import (
    CumoraConfigurationError,
    CumoraContractError,
    CumoraUnavailableError,
)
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


class APICumoraClient(CumoraClient):
    def __init__(self, *, base_url: str, api_key: str = "", timeout_seconds: int = 15,
                 max_retries: int = 2, verify_ssl: bool = True) -> None:
        if not base_url:
            raise CumoraConfigurationError("CUMORA_BASE_URL is required")
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._verify_ssl = verify_ssl

    def _request(self, method: str, path: str, json: dict | None = None):
        url = f"{self._base_url}{path}"
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["X-API-Key"] = self._api_key
        last: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                with httpx.Client(timeout=self._timeout, verify=self._verify_ssl) as client:
                    return client.request(method, url, headers=headers, json=json)
            except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as exc:
                last = exc
                if attempt < self._max_retries:
                    time.sleep(0.5 * (attempt + 1))
        raise CumoraUnavailableError(f"Cumora unreachable: {last}")

    def _parse(self, resp, model, path):
        if resp.status_code not in (200, 201):
            raise CumoraContractError(f"{path}: HTTP {resp.status_code}")
        try:
            return model(**resp.json())
        except Exception as exc:  # noqa: BLE001
            raise CumoraContractError(f"{path}: unexpected shape: {exc}")

    def health_check(self) -> HealthStatus:
        started = time.monotonic()
        try:
            resp = self._request("GET", "/health")
        except CumoraUnavailableError as exc:
            return HealthStatus(mode="REMOTE", available=False, healthy=False, message=str(exc))
        return HealthStatus(
            mode="REMOTE", available=True, healthy=resp.status_code == 200,
            latency_ms=int((time.monotonic() - started) * 1000),
        )

    def get_workspace(self) -> dict:
        return self._request("GET", "/api/v1/workspace").json()

    def list_channels(self) -> list[Channel]:
        resp = self._request("GET", "/api/v1/channels")
        if resp.status_code != 200:
            raise CumoraContractError(f"list_channels: HTTP {resp.status_code}")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", [])
        return [Channel(**c) for c in items]

    def get_channel(self, channel_id: str) -> Channel:
        return self._parse(self._request("GET", f"/api/v1/channels/{channel_id}"), Channel, "get_channel")

    def create_channel(self, request: CreateChannelRequest) -> Channel:
        return self._parse(self._request("POST", "/api/v1/channels", json=request.model_dump()), Channel, "create_channel")

    def update_channel(self, channel_id: str, request: CreateChannelRequest) -> Channel:
        return self._parse(self._request("PUT", f"/api/v1/channels/{channel_id}", json=request.model_dump()), Channel, "update_channel")

    def archive_channel(self, channel_id: str) -> None:
        self._request("DELETE", f"/api/v1/channels/{channel_id}")

    def list_members(self) -> list[Member]:
        resp = self._request("GET", "/api/v1/members")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", [])
        return [Member(**m) for m in items]

    def get_member(self, member_id: str) -> Member:
        return self._parse(self._request("GET", f"/api/v1/members/{member_id}"), Member, "get_member")

    def create_case_room(self, request: CreateCaseRoomRequest) -> CaseRoom:
        return self._parse(self._request("POST", "/api/v1/rooms", json=request.model_dump()), CaseRoom, "create_case_room")

    def update_case_room(self, room_id: str, request: CreateCaseRoomRequest) -> CaseRoom:
        return self._parse(self._request("PUT", f"/api/v1/rooms/{room_id}", json=request.model_dump()), CaseRoom, "update_case_room")

    def archive_case_room(self, room_id: str) -> None:
        self._request("DELETE", f"/api/v1/rooms/{room_id}")

    def post_activity(self, request: PostActivityRequest) -> Activity:
        return self._parse(self._request("POST", "/api/v1/activities", json=request.model_dump()), Activity, "post_activity")

    def post_system_message(self, request: PostSystemMessageRequest) -> Message:
        return self._parse(self._request("POST", f"/api/v1/rooms/{request.room_id}/messages", json=request.model_dump()), Message, "post_system_message")

    def create_thread(self, request: CreateThreadRequest) -> Discussion:
        return self._parse(self._request("POST", f"/api/v1/rooms/{request.room_id}/threads", json=request.model_dump()), Discussion, "create_thread")

    def post_thread_message(self, request: PostThreadMessageRequest) -> Message:
        return self._parse(self._request("POST", f"/api/v1/threads/{request.thread_id}/messages", json=request.model_dump()), Message, "post_thread_message")

    def list_room_messages(self, room_id: str) -> list[Message]:
        resp = self._request("GET", f"/api/v1/rooms/{room_id}/messages")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", [])
        return [Message(**m) for m in items]

    def list_room_threads(self, room_id: str) -> list[Discussion]:
        resp = self._request("GET", f"/api/v1/rooms/{room_id}/threads")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", [])
        return [Discussion(**t) for t in items]

    def send_notification(self, request: SendNotificationRequest) -> Notification:
        return self._parse(self._request("POST", "/api/v1/notifications", json=request.model_dump()), Notification, "send_notification")

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        return self._parse(self._request("GET", f"/api/v1/operations/{operation_id}"), OperationStatus, "get_operation_status")
