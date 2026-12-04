"""HTTP transport for a real WeKnora deployment (LOCAL / REMOTE modes).

Verified against a running WeKnora instance. The real contract differs from
the original assumed contract:

  - Auth header is ``X-API-Key: <key>`` (NOT ``Authorization: Bearer``).
  - Workspaces are called "tenants": ``GET /api/v1/tenants``.
  - Knowledge bases: ``GET /api/v1/knowledge-bases``.
  - Search: ``POST /api/v1/knowledge-search`` (requires ``knowledge_base_ids``).
  - Responses are wrapped in ``{"data": ..., "success": true}``.

The API key is held in memory only — it is never logged and never returned.
"""
from __future__ import annotations

import time
from typing import Any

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
    ManualKnowledgeRequest,
    OperationResult,
    OperationStatus,
    PublishRequest,
    SearchRequest,
    SearchResponse,
    SourceReference,
    Workspace,
)


def _unwrap(data: Any) -> Any:
    """Unwrap WeKnora's ``{"data": ..., "success": ...}`` envelope."""
    while isinstance(data, dict) and set(data.keys()) <= {"data", "success", "error"} and "data" in data:
        data = data["data"]
    return data


def _as_list(data: Any) -> list[Any]:
    """Extract a list from WeKnora's response shapes (defensive)."""
    items = _unwrap(data)
    if isinstance(items, list):
        return items
    if isinstance(items, dict):
        for key in ("items", "results", "hits", "chunks", "knowledge", "records"):
            value = items.get(key)
            if isinstance(value, list):
                return value
    return []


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
            headers["X-API-Key"] = self._api_key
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
            # /api/v1/tenants verifies both connectivity AND the API key.
            resp = self._request("GET", "/api/v1/tenants")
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

    def get_workspace(self) -> dict:
        resp = self._request("GET", "/api/v1/tenants")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_workspace: HTTP {resp.status_code}")
        return resp.json()

    def list_workspaces(self) -> list[Workspace]:
        resp = self._request("GET", "/api/v1/tenants")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"list_workspaces: HTTP {resp.status_code}")
        items = _as_list(resp.json())
        workspaces: list[Workspace] = []
        for w in items:
            if not isinstance(w, dict):
                continue
            workspaces.append(
                Workspace(
                    workspace_id=str(w.get("id") or w.get("tenant_id") or ""),
                    name=str(w.get("name") or ""),
                    description=w.get("description"),
                )
            )
        return workspaces

    def list_knowledge_bases(self) -> list[KnowledgeBase]:
        resp = self._request("GET", "/api/v1/knowledge-bases")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"list_knowledge_bases: HTTP {resp.status_code}")
        items = _as_list(resp.json())
        kbs: list[KnowledgeBase] = []
        for kb in items:
            if not isinstance(kb, dict):
                continue
            tenant_id = kb.get("tenant_id")
            kbs.append(
                KnowledgeBase(
                    knowledge_base_id=str(kb.get("id") or ""),
                    workspace_id=str(tenant_id) if tenant_id is not None else None,
                    name=str(kb.get("name") or ""),
                    description=kb.get("description"),
                    document_count=kb.get("document_count"),
                    scope_code=kb.get("scope_code"),
                )
            )
        return kbs

    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase:
        resp = self._request("GET", f"/api/v1/knowledge-bases/{knowledge_base_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_knowledge_base: HTTP {resp.status_code}")
        kb = _unwrap(resp.json())
        if not isinstance(kb, dict):
            raise WeKnoraContractError("get_knowledge_base: expected an object")
        tenant_id = kb.get("tenant_id")
        return KnowledgeBase(
            knowledge_base_id=str(kb.get("id") or knowledge_base_id),
            workspace_id=str(tenant_id) if tenant_id is not None else None,
            name=str(kb.get("name") or ""),
            description=kb.get("description"),
            document_count=kb.get("document_count"),
            scope_code=kb.get("scope_code"),
        )

    def search_knowledge(self, request: SearchRequest) -> SearchResponse:
        body: dict[str, Any] = {"query": request.query}
        if request.knowledge_base_ids:
            body["knowledge_base_ids"] = request.knowledge_base_ids
        if request.workspace_id:
            body["tenant_id"] = request.workspace_id
        if request.max_results:
            body["top_k"] = request.max_results

        resp = self._request("POST", "/api/v1/knowledge-search", json=body)
        if resp.status_code in (404, 405):
            # Newer WeKnora versions expose search as GET /api/v1/knowledge/search.
            resp = self._request(
                "GET",
                "/api/v1/knowledge/search",
                params={"keyword": request.query, "limit": request.max_results or 20},
            )
        if resp.status_code != 200:
            raise WeKnoraContractError(f"search_knowledge: HTTP {resp.status_code}")
        data = resp.json()
        if data.get("success") is False:
            err = (data.get("error") or {}).get("message", "unknown error")
            raise WeKnoraContractError(f"search_knowledge: {err}")
        raw_items = _as_list(data)
        hits = [map_raw_hit(self._normalize_hit(i)) for i in raw_items if isinstance(i, dict)]
        return SearchResponse(hits=hits, total=len(hits), raw=data)

    @staticmethod
    def _normalize_hit(raw: dict[str, Any]) -> dict[str, Any]:
        """Map WeKnora search-hit field names onto the normalized hit contract."""
        return {
            "knowledge_id": raw.get("knowledge_id") or raw.get("id") or raw.get("chunk_id"),
            "knowledge_base_id": raw.get("knowledge_base_id") or raw.get("kb_id"),
            "workspace_id": raw.get("tenant_id"),
            "title": raw.get("title") or raw.get("document_name") or raw.get("name") or "",
            "scope_code": raw.get("scope_code"),
            "status": raw.get("status") or raw.get("knowledge_status"),
            "source_url": raw.get("source_url"),
            "source_type": raw.get("source_type"),
            "tags": raw.get("tags") or [],
            "content_hash": raw.get("content_hash"),
            "quoted_text": raw.get("quoted_text") or raw.get("content") or raw.get("snippet") or "",
            "relevance_score": raw.get("relevance_score", raw.get("score", 0.0)),
        }

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem:
        resp = self._request("GET", f"/api/v1/knowledge/{knowledge_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_knowledge_item: HTTP {resp.status_code}")
        item = _unwrap(resp.json())
        if not isinstance(item, dict):
            raise WeKnoraContractError("get_knowledge_item: expected an object")
        return KnowledgeItem(
            external_knowledge_id=str(item.get("id") or knowledge_id),
            title=str(item.get("title") or item.get("name") or ""),
            content=str(item.get("content") or item.get("text") or ""),
            scope_code=item.get("scope_code"),
            version=item.get("version"),
            status=item.get("status"),
            source_url=item.get("source_url"),
        )

    def get_source_reference(self, reference_id: str) -> SourceReference:
        resp = self._request("GET", f"/api/v1/references/{reference_id}")
        if resp.status_code != 200:
            raise WeKnoraContractError(f"get_source_reference: HTTP {resp.status_code}")
        ref = _unwrap(resp.json())
        if not isinstance(ref, dict):
            raise WeKnoraContractError("get_source_reference: expected an object")
        return SourceReference(
            reference_id=reference_id,
            knowledge_id=str(ref.get("knowledge_id") or ref.get("id") or ""),
            source_url=ref.get("source_url"),
            source_type=ref.get("source_type"),
            quoted_text=str(ref.get("quoted_text") or ref.get("content") or ""),
        )

    def create_manual_knowledge(self, request: ManualKnowledgeRequest) -> OperationResult:
        """Create manual Markdown knowledge (human-approved Q&A sync).

        The caller gates this on WEKNORA_ENABLE_WRITE and on a human action;
        the transport performs exactly one documented POST.
        """
        path = f"/api/v1/knowledge-bases/{request.knowledge_base_id}/knowledge/manual"
        payload = {
            "title": request.title,
            "content": request.content,
            "status": request.status,
            "channel": request.channel,
        }
        resp = self._request("POST", path, json=payload)
        if resp.status_code not in (200, 201):
            raise WeKnoraContractError(
                f"create_manual_knowledge: HTTP {resp.status_code} {resp.text[:200]}"
            )
        data = _unwrap(resp.json())
        if not isinstance(data, dict):
            raise WeKnoraContractError("create_manual_knowledge: expected an object")
        knowledge_id = data.get("id") or data.get("knowledge_id")
        return OperationResult(
            operation_id=str(knowledge_id or ""),
            status="SUCCEEDED",
            external_knowledge_id=str(knowledge_id) if knowledge_id else None,
        )

    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult:
        raise UnsupportedOperationError("WeKnora writes are disabled in REMOTE mode")

    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult:
        raise UnsupportedOperationError("WeKnora writes are disabled in REMOTE mode")

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        raise UnsupportedOperationError("WeKnora writes are disabled in REMOTE mode")
