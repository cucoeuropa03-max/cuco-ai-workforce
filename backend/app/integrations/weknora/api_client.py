"""HTTP transport for a real WeKnora deployment (LOCAL / REMOTE modes).

The assumed REST contract is documented in ``docs/weknora_integration.md``. It
MUST be verified against the deployed WeKnora version before production use:
every method validates the response shape and raises
:class:`WeKnoraContractError` rather than fabricating a result.

The API key is held in memory only — it is never logged and never returned.
"""
from __future__ import annotations

import time

import httpx

from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.exceptions import (
    UnsupportedOperationError,
    WeKnoraConfigurationError,
    WeKnoraContractError,
    WeKnoraUnavailableError,
)
from app.integrations.weknora.health import HealthStatus
from app.integrations.weknora.mapper import map_raw_hit
from app.integrations.weknora.models import (
    DraftRequest,
    KnowledgeBase,
    KnowledgeItem,
    OperationResult,
    OperationStatus,
    PublishRequest,
    SearchRequest,
    SearchResponse,
    SourceReference,
    Workspace,
)


class APIWeKnoraClient(WeKnoraClient):
    """Talks to a real WeKnora REST API over HTTP."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str = "",
        workspace_id: str = "",
        timeout_seconds: int = 15,
        max_retries: int = 2,
        verify_ssl: bool = True,
    ) -> None:
        if not base_url:
            raise WeKnoraConfigurationError("WEKNORA_BASE_URL is required")
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._workspace_id = workspace_id
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._verify_ssl = verify_ssl

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _request(
        self, method: str, path: str, *, json: dict | None = None, params: dict | None = None
    ) -> httpx.Response:
        url = f"{self._base_url}{path}"
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                with httpx.Client(timeout=self._timeout, verify=self._verify_ssl) as client:
                    return client.request(
                        method, url, headers=self._headers(), json=json, params=params
                    )
            except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    time.sleep(0.5 * (attempt + 1))
        raise WeKnoraUnavailableError(f"WeKnora unreachable: {last_exc}")

    def health_check(self) -> HealthStatus:
        started = time.monotonic()
        try:
            resp = self._request("GET", "/health")
        except WeKnoraUnavailableError as exc:
            return HealthStatus(
                mode="REMOTE",
                available=False,
                healthy=False,
                latency_ms=int((time.monotonic() - started) * 1000),
                message=str(exc),
                workspace_configured=bool(self._workspace_id),
                write_enabled=False,
            )
        latency_ms = int((time.monotonic() - started) * 1000)
        healthy = resp.status_code == 200
        return HealthStatus(
            mode="REMOTE",
            available=True,
            healthy=healthy,
            latency_ms=latency_ms,
            message=None if healthy else f"HTTP {resp.status_code}",
            workspace_configured=bool(self._workspace_id),
            write_enabled=False,
        )

    def list_workspaces(self) -> list[Workspace]:
        resp = self._request("GET", "/api/v1/workspaces")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"list_workspaces: HTTP {resp.status_code}")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", data.get("data"))
        if not isinstance(items, list):
            raise WeKnoraContractError("list_workspaces: expected a list")
        return [Workspace(**w) for w in items]

    def list_knowledge_bases(self) -> list[KnowledgeBase]:
        path = "/api/v1/knowledge-bases"
        params = {"workspace_id": self._workspace_id} if self._workspace_id else None
        resp = self._request("GET", path, params=params)
        if resp.status_code != 200:
            raise WeKnoraContractError(f"list_knowledge_bases: HTTP {resp.status_code}")
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", data.get("data"))
        if not isinstance(items, list):
            raise WeKnoraContractError("list_knowledge_bases: expected a list")
        return [KnowledgeBase(**kb) for kb in items]

    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase:
        resp = self._request("GET", f"/api/v1/knowledge-bases/{knowledge_base_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_knowledge_base: HTTP {resp.status_code}")
        return KnowledgeBase(**resp.json())

    def search_knowledge(self, request: SearchRequest) -> SearchResponse:
        body = request.model_dump()
        resp = self._request("POST", "/api/v1/search", json=body)
        if resp.status_code != 200:
            raise WeKnoraContractError(f"search_knowledge: HTTP {resp.status_code}")
        data = resp.json()
        raw_items = data.get("results") or data.get("hits") or data.get("items")
        if not isinstance(raw_items, list):
            raise WeKnoraContractError("search_knowledge: expected a results list")
        hits = [map_raw_hit(i) for i in raw_items]
        return SearchResponse(
            hits=hits,
            total=len(hits),
            raw=data,
        )

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem:
        resp = self._request("GET", f"/api/v1/knowledge/{knowledge_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_knowledge_item: HTTP {resp.status_code}")
        return KnowledgeItem(**resp.json())

    def get_source_reference(self, reference_id: str) -> SourceReference:
        resp = self._request("GET", f"/api/v1/references/{reference_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_source_reference: HTTP {resp.status_code}")
        return SourceReference(**resp.json())

    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult:
        resp = self._request("POST", "/api/v1/knowledge/drafts", json=request.model_dump())
        if resp.status_code not in (200, 201):
            raise WeKnoraContractError(f"create_knowledge_draft: HTTP {resp.status_code}")
        return OperationResult(**resp.json())

    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult:
        resp = self._request("POST", "/api/v1/knowledge/publish", json=request.model_dump())
        if resp.status_code not in (200, 201):
            raise WeKnoraContractError(f"publish_approved_knowledge: HTTP {resp.status_code}")
        return OperationResult(**resp.json())

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        resp = self._request("GET", f"/api/v1/operations/{operation_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_operation_status: HTTP {resp.status_code}")
        return OperationStatus(**resp.json())
