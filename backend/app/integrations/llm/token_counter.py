"""Token counting — provider-native when available, deterministic estimate
otherwise. An estimate is NEVER presented as a provider-verified count."""
from __future__ import annotations

from app.integrations.llm.models import LLMRequest
from app.integrations.llm.provider_registry import ProviderRegistry
from app.models.enums import LLMCapability, LLMProviderCode


class TokenCounter:
    def __init__(self, registry: ProviderRegistry | None = None) -> None:
        from app.integrations.llm.provider_registry import get_provider_registry

        self._registry = registry or get_provider_registry()

    def count(self, provider_code: LLMProviderCode, request: LLMRequest) -> int:
        provider = self._registry.get(provider_code)
        if provider is None:
            return self._estimate(request)
        if not provider.supports_capability(LLMCapability.TOKEN_COUNTING):
            return self._estimate(request)
        try:
            return provider.count_tokens(request)
        except Exception:
            return self._estimate(request)

    @staticmethod
    def _estimate(request: LLMRequest) -> int:
        text = " ".join(
            part for part in (
                request.system_instructions,
                request.business_context,
                request.user_content,
            ) if part
        )
        return max(1, len(text) // 4)
