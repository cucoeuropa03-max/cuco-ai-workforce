"""Anthropic Claude provider — official Messages API.

Contracts (Anthropic Messages API, ``anthropic-version`` header, ``/v1/models``
discovery, ``/v1/messages/count_tokens``) are documented in
``docs/anthropic_integration.md`` and MUST be verified against the live API
before production use. Model ids are never hardcoded: they come from
``ANTHROPIC_DEFAULT_MODEL``, dynamic discovery, or the router.

The API key is held in memory only — it is never logged and never returned.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any

import httpx

from app.integrations.llm.base_provider import LLMProvider
from app.integrations.llm.exceptions import (
    LLMConfigurationError,
    LLMTimeout,
    ModelUnavailable,
    ProviderUnavailable,
    RateLimitExceeded,
    UnsupportedCapability,
)
from app.integrations.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelInfo,
    ProviderHealth,
)
from app.integrations.llm.request_mapper import to_anthropic_payload, to_structured_system
from app.integrations.llm.response_mapper import from_anthropic_response
from app.models.enums import (
    LLMCapability,
    LLMModelStatus,
    LLMProviderCode,
)

_DEFAULT_MAX_TOKENS = 1024


def _map_http_error(exc: Exception, status_code: int | None) -> Exception:
    if isinstance(exc, httpx.TimeoutException):
        return LLMTimeout("anthropic timed out")
    if status_code == 429:
        return RateLimitExceeded("anthropic rate limit")
    if status_code in (401, 403):
        return LLMConfigurationError("anthropic API key rejected")
    if status_code == 404:
        return ModelUnavailable("anthropic model not found")
    if status_code and status_code >= 500:
        return ProviderUnavailable("anthropic service unavailable")
    return ProviderUnavailable(f"anthropic request failed: {exc}")


class AnthropicLLMProvider(LLMProvider):
    provider_code = LLMProviderCode.ANTHROPIC

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        api_version: str,
        default_model: str,
        timeout_seconds: int = 60,
        max_retries: int = 2,
        workspace_id: str = "",
        enable_tools: bool = False,
    ) -> None:
        if not api_key:
            raise LLMConfigurationError("ANTHROPIC_API_KEY is not configured")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._api_version = api_version
        self._default_model = default_model
        self._timeout = timeout_seconds
        self._workspace_id = workspace_id
        self._enable_tools = enable_tools

    def _headers(self) -> dict[str, str]:
        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": self._api_version,
            "content-type": "application/json",
        }
        return headers

    def health_check(self) -> ProviderHealth:
        configured = bool(self._api_key)
        if not configured:
            return ProviderHealth(
                provider="anthropic", mode="ANTHROPIC", available=False,
                healthy=False, configured=False,
                message="ANTHROPIC_API_KEY not configured",
            )
        try:
            with httpx.Client(timeout=min(self._timeout, 10)) as client:
                resp = client.get(
                    f"{self._base_url}/v1/models", headers=self._headers()
                )
            healthy = resp.status_code < 500
            return ProviderHealth(
                provider="anthropic", mode="ANTHROPIC", available=healthy,
                healthy=healthy, configured=True, circuit_state="CLOSED",
                latency_ms=0,
                message=None if healthy else f"anthropic health status {resp.status_code}",
            )
        except httpx.TimeoutException:
            return ProviderHealth(
                provider="anthropic", mode="ANTHROPIC", available=False,
                healthy=False, configured=True, message="health check timed out",
            )

    def list_models(self) -> list[ModelInfo]:
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.get(f"{self._base_url}/v1/models", headers=self._headers())
        if resp.status_code != 200:
            raise _map_http_error(None, resp.status_code)  # type: ignore[arg-type]
        data = resp.json().get("data") or []
        now = datetime.now(timezone.utc)
        models: list[ModelInfo] = []
        for item in data:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            models.append(
                ModelInfo(
                    provider="anthropic",
                    model_id=item["id"],
                    display_name=item.get("display_name") or item["id"],
                    status=LLMModelStatus.ACTIVE,
                    context_window=None,
                    capabilities=[LLMCapability.STRUCTURED_OUTPUT,
                                  LLMCapability.TOKEN_COUNTING],
                    supports_streaming=True,
                    supports_structured_output=True,
                    supports_tools=self._enable_tools,
                    supports_token_counting=True,
                    supports_reasoning=False,
                    supports_vision=False,
                    discovered_at=now,
                    last_verified_at=now,
                    metadata_source="anthropic/models",
                )
            )
        return models

    def get_model(self, model_id: str) -> ModelInfo:
        for m in self.list_models():
            if m.model_id == model_id:
                return m
        raise ModelUnavailable(f"anthropic model not found: {model_id}")

    def count_tokens(self, request: LLMRequest) -> int:
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/v1/messages/count_tokens",
                    headers=self._headers(),
                    json={
                        "model": request.model_id or self._default_model,
                        "messages": [{"role": "user",
                                      "content": request.user_content or ""}],
                    },
                )
            if resp.status_code != 200:
                raise _map_http_error(None, resp.status_code)  # type: ignore[arg-type]
            return int((resp.json().get("input_tokens") or 0))
        except Exception:
            # Token counting is best-effort; fall back to a rough estimate.
            return max(1, len((request.user_content or "") + (request.system_instructions or "")) // 4)

    def generate(self, request: LLMRequest) -> LLMResponse:
        return self._complete(request, structured=False)

    def generate_structured(self, request: LLMRequest, response_schema: Any) -> LLMResponse:
        return self._complete(request, structured=True, response_schema=response_schema)

    def _complete(
        self,
        request: LLMRequest,
        *,
        structured: bool,
        response_schema: Any = None,
    ) -> LLMResponse:
        model_id = request.model_id or self._default_model
        if not model_id:
            raise LLMConfigurationError(
                "no anthropic model configured; set ANTHROPIC_DEFAULT_MODEL or "
                "select one via the router"
            )
        max_tokens = request.max_output_tokens or _DEFAULT_MAX_TOKENS
        payload = to_anthropic_payload(request, model_id, max_tokens)
        if structured:
            payload["system"] = to_structured_system(payload.get("system"), response_schema)

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/v1/messages", headers=self._headers(), json=payload
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeout("anthropic timed out") from exc
        except httpx.HTTPError as exc:
            raise _map_http_error(exc, None) from exc

        if resp.status_code != 200:
            raise _map_http_error(None, resp.status_code)  # type: ignore[arg-type]
        return from_anthropic_response(request, resp.json(), structured=structured)

    def stream(self, request: LLMRequest) -> Iterator[LLMResponse]:
        # Streaming is supported but the default path is non-streaming. A
        # minimal single-aggregate implementation keeps the interface honest.
        yield self.generate(request)

    def supports_capability(self, capability: LLMCapability) -> bool:
        if capability == LLMCapability.STREAMING:
            return True
        if capability == LLMCapability.STRUCTURED_OUTPUT:
            return True
        if capability == LLMCapability.TOKEN_COUNTING:
            return True
        if capability == LLMCapability.TOOLS:
            return self._enable_tools
        return False

    def get_usage(self, response: LLMResponse) -> LLMUsage:
        return LLMUsage(
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cached_tokens=response.cached_tokens,
            cost_amount=response.cost_amount,
            cost_currency=response.cost_currency,
        )
