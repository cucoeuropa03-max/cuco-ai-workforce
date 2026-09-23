"""LLM provider abstraction.

Every provider (Mock, Anthropic, DeepSeek) implements the same interface so the
service layer never knows which backend it is talking to. A capability a
provider does not support raises :class:`UnsupportedCapability` — never a fake
result. A disabled layer degrades safely instead of fabricating an answer.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any

from app.integrations.llm.exceptions import ProviderUnavailable, UnsupportedCapability
from app.integrations.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelInfo,
    ProviderHealth,
)
from app.models.enums import LLMCapability, LLMProviderCode


class LLMProvider(ABC):
    """Interface every LLM backend must implement."""

    provider_code: LLMProviderCode

    @abstractmethod
    def health_check(self) -> ProviderHealth: ...

    @abstractmethod
    def list_models(self) -> list[ModelInfo]: ...

    @abstractmethod
    def get_model(self, model_id: str) -> ModelInfo: ...

    @abstractmethod
    def count_tokens(self, request: LLMRequest) -> int: ...

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse: ...

    @abstractmethod
    def generate_structured(
        self, request: LLMRequest, response_schema: Any
    ) -> LLMResponse: ...

    @abstractmethod
    def stream(self, request: LLMRequest) -> Iterator[LLMResponse]: ...

    @abstractmethod
    def supports_capability(self, capability: LLMCapability) -> bool: ...

    @abstractmethod
    def get_usage(self, response: LLMResponse) -> LLMUsage: ...

    def _unsupported(self, capability: str) -> None:
        raise UnsupportedCapability(
            f"{self.provider_code.value} does not support {capability}"
        )


class DisabledLLMProvider(LLMProvider):
    """Used when ``LLM_MODE=DISABLED``.

    The platform stays up, but every reasoning capability reports unavailable.
    ``generate`` raises :class:`ProviderUnavailable` so callers degrade safely
    instead of producing an ungrounded business conclusion.
    """

    provider_code = LLMProviderCode.MOCK

    def _disabled(self) -> None:
        raise ProviderUnavailable("LLM layer is disabled")

    def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            provider="disabled",
            mode="DISABLED",
            available=False,
            healthy=True,
            configured=False,
            message="LLM layer is disabled",
        )

    def list_models(self) -> list[ModelInfo]:
        self._disabled()

    def get_model(self, model_id: str) -> ModelInfo:
        self._disabled()

    def count_tokens(self, request: LLMRequest) -> int:
        self._disabled()

    def generate(self, request: LLMRequest) -> LLMResponse:
        self._disabled()

    def generate_structured(self, request: LLMRequest, response_schema: Any) -> LLMResponse:
        self._disabled()

    def stream(self, request: LLMRequest) -> Iterator[LLMResponse]:
        self._disabled()

    def supports_capability(self, capability: LLMCapability) -> bool:
        return False

    def get_usage(self, response: LLMResponse) -> LLMUsage:
        return LLMUsage()
