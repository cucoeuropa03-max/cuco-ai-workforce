"""WeKnora client abstraction.

Every backend (Mock, API, MCP) implements the same interface so the service
layer never knows which transport it is talking to. Capabilities a backend does
not support raise :class:`UnsupportedOperationError` — never a fake result.
"""
from abc import ABC, abstractmethod

from app.integrations.weknora.exceptions import (
    UnsupportedOperationError,
    WeKnoraUnavailableError,
)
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


class WeKnoraClient(ABC):
    """Interface every WeKnora transport must implement."""

    @abstractmethod
    def health_check(self) -> HealthStatus: ...

    @abstractmethod
    def list_workspaces(self) -> list[Workspace]: ...

    @abstractmethod
    def list_knowledge_bases(self) -> list[KnowledgeBase]: ...

    @abstractmethod
    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase: ...

    @abstractmethod
    def search_knowledge(self, request: SearchRequest) -> SearchResponse: ...

    @abstractmethod
    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem: ...

    @abstractmethod
    def get_source_reference(self, reference_id: str) -> SourceReference: ...

    @abstractmethod
    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult: ...

    @abstractmethod
    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult: ...

    @abstractmethod
    def get_operation_status(self, operation_id: str) -> OperationStatus: ...

    @abstractmethod
    def create_manual_knowledge(self, request: ManualKnowledgeRequest) -> OperationResult:
        """Write a human-approved Q&A note into a knowledge base."""


class DisabledWeKnoraClient(WeKnoraClient):
    """Used when ``WEKNORA_MODE=DISABLED``.

    The platform stays up, but every knowledge capability reports unavailable.
    Search raises :class:`WeKnoraUnavailableError` so callers degrade safely
    instead of producing a fabricated answer.
    """

    def health_check(self) -> HealthStatus:
        return HealthStatus(
            mode="DISABLED", available=False, healthy=True, message="WeKnora is disabled"
        )

    def _disabled(self) -> None:
        raise WeKnoraUnavailableError("WeKnora is disabled")

    def list_workspaces(self) -> list[Workspace]:
        self._disabled()

    def list_knowledge_bases(self) -> list[KnowledgeBase]:
        self._disabled()

    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase:
        self._disabled()

    def search_knowledge(self, request: SearchRequest) -> SearchResponse:
        self._disabled()

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem:
        self._disabled()

    def get_source_reference(self, reference_id: str) -> SourceReference:
        self._disabled()

    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult:
        raise UnsupportedOperationError("Knowledge writes are disabled")

    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult:
        raise UnsupportedOperationError("Knowledge writes are disabled")

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        raise UnsupportedOperationError("Knowledge writes are disabled")

    def create_manual_knowledge(self, request: ManualKnowledgeRequest) -> OperationResult:
        raise UnsupportedOperationError("Knowledge writes are disabled")
