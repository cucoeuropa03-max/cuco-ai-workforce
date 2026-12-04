"""MCP transport for WeKnora (optional adapter).

WeKnora exposes an MCP server for RAG over tool calls. This adapter implements
the same :class:`WeKnoraClient` interface, but the MCP transport requires an MCP
client runtime that is NOT bundled with this build. Until an MCP client is
wired in, every method raises :class:`UnsupportedOperationError` honestly — the
class exists so the interface boundary is fixed and the MCP adapter can be
completed later without touching the service layer.
"""
from __future__ import annotations

from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.exceptions import UnsupportedOperationError
from app.integrations.weknora.health import HealthStatus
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


class MCPWeKnoraClient(WeKnoraClient):
    """MCP-backed WeKnora client (not yet wired to an MCP runtime)."""

    def __init__(self, *, base_url: str, api_key: str = "", workspace_id: str = "",
                 timeout_seconds: int = 15, max_retries: int = 2,
                 verify_ssl: bool = True) -> None:
        self._base_url = base_url
        self._workspace_id = workspace_id

    def _unsupported(self) -> None:
        raise UnsupportedOperationError(
            "MCP transport is not available in this build; use MOCK or the REST adapter"
        )

    def health_check(self) -> HealthStatus:
        return HealthStatus(
            mode="REMOTE",
            available=False,
            healthy=False,
            message="MCP transport not wired in this build",
            workspace_configured=bool(self._workspace_id),
            write_enabled=False,
        )

    def list_workspaces(self) -> list[Workspace]:
        self._unsupported()

    def list_knowledge_bases(self) -> list[KnowledgeBase]:
        self._unsupported()

    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase:
        self._unsupported()

    def search_knowledge(self, request: SearchRequest) -> SearchResponse:
        self._unsupported()

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem:
        self._unsupported()

    def get_source_reference(self, reference_id: str) -> SourceReference:
        self._unsupported()

    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult:
        self._unsupported()

    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult:
        self._unsupported()

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        self._unsupported()

    def create_manual_knowledge(self, request: ManualKnowledgeRequest) -> OperationResult:
        self._unsupported()
