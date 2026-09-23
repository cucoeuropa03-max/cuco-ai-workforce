"""Builds LLM providers from trusted configuration only.

The mode / base URL / API keys come from ``settings`` — never from a request —
so callers cannot switch providers, change base URLs, or inject keys.
"""
from __future__ import annotations

from app.core.config import settings
from app.integrations.llm.anthropic_provider import AnthropicLLMProvider
from app.integrations.llm.base_provider import DisabledLLMProvider, LLMProvider
from app.integrations.llm.deepseek_provider import DeepSeekLLMProvider
from app.integrations.llm.exceptions import LLMConfigurationError
from app.integrations.llm.mock_provider import MockLLMProvider
from app.models.enums import LLMMode, LLMProviderCode


def _anthropic() -> AnthropicLLMProvider:
    return AnthropicLLMProvider(
        api_key=settings.ANTHROPIC_API_KEY,
        base_url=settings.ANTHROPIC_BASE_URL,
        api_version=settings.ANTHROPIC_API_VERSION,
        default_model=settings.ANTHROPIC_DEFAULT_MODEL,
        timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
        max_retries=settings.LLM_MAX_RETRIES,
        workspace_id=settings.ANTHROPIC_WORKSPACE_ID,
        enable_tools=settings.LLM_ENABLE_TOOLS,
    )


def _deepseek() -> DeepSeekLLMProvider:
    return DeepSeekLLMProvider(
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        default_model=settings.DEEPSEEK_DEFAULT_MODEL,
        timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
        max_retries=settings.LLM_MAX_RETRIES,
        api_format=settings.DEEPSEEK_API_FORMAT,
    )


def build_provider(provider_code: LLMProviderCode) -> LLMProvider:
    if provider_code == LLMProviderCode.MOCK:
        return MockLLMProvider()
    if provider_code == LLMProviderCode.ANTHROPIC:
        return _anthropic()
    if provider_code == LLMProviderCode.DEEPSEEK:
        return _deepseek()
    raise LLMConfigurationError(f"unknown provider: {provider_code}")


def active_mode() -> LLMMode:
    return LLMMode(settings.LLM_MODE.strip().upper())


def default_provider_code() -> LLMProviderCode:
    mode = active_mode()
    if mode == LLMMode.MOCK:
        return LLMProviderCode.MOCK
    if mode == LLMMode.ANTHROPIC:
        return LLMProviderCode.ANTHROPIC
    if mode == LLMMode.DEEPSEEK:
        return LLMProviderCode.DEEPSEEK
    if mode == LLMMode.HYBRID:
        # HYBRID: use the configured default provider, falling back to mock.
        try:
            return LLMProviderCode(settings.LLM_DEFAULT_PROVIDER.strip().lower())
        except ValueError:
            return LLMProviderCode.MOCK
    if mode == LLMMode.DISABLED:
        raise LLMConfigurationError("LLM layer is disabled")
    raise LLMConfigurationError(f"unknown LLM_MODE: {settings.LLM_MODE}")


def build_registry_providers() -> dict[LLMProviderCode, LLMProvider]:
    """Build the providers that are available under the current mode.

    Returns a mapping of provider code -> provider. A provider that is not
    configured (missing key) is omitted rather than failing loudly, so the
    registry always has at least the mock provider available for safe fallback.
    """
    mode = active_mode()
    providers: dict[LLMProviderCode, LLMProvider] = {}

    if mode == LLMMode.DISABLED:
        return {LLMProviderCode.MOCK: DisabledLLMProvider()}

    providers[LLMProviderCode.MOCK] = MockLLMProvider()

    if mode in (LLMMode.ANTHROPIC, LLMMode.HYBRID) and settings.ANTHROPIC_API_KEY:
        providers[LLMProviderCode.ANTHROPIC] = _anthropic()

    if mode in (LLMMode.DEEPSEEK, LLMMode.HYBRID) and settings.DEEPSEEK_API_KEY:
        providers[LLMProviderCode.DEEPSEEK] = _deepseek()

    return providers
