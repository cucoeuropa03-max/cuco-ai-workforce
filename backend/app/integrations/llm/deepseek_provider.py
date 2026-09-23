"""DeepSeek provider — OpenAI-compatible Chat Completions API.

Contracts (``/chat/completions``, ``/models``, Bearer auth) are documented in
``docs/deepseek_integration.md`` and MUST be verified against the live API
before production use. Model ids are never hardcoded: they come from
``DEEPSEEK_DEFAULT_MODEL``, dynamic discovery, or the router.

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
)
from app.integrations.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelInfo,
    ProviderHealth,
)
from app.integrations.llm.request_mapper import to_deepseek_payload
from app.integrations.llm.response_mapper import from_deepseek_response
from app.models.enums import (
    LLMCapability,
    LLMModelStatus,
    LLMProviderCode,
)

_DEFAULT_MAX_TOKENS = 1024


def _map_http_error(exc: Exception | None, status_code: int | None) -> Exception:
    if isinstance(exc, httpx.TimeoutException):
        return LLMTimeout("deepseek timed out")
    if status_code == 429:
        return RateLimitExceeded("deepseek rate limit")
    if status_code in (401, 403):
        return LLMConfigurationError("deepseek API key rejected")
    if status_code == 404:
        return ModelUnavailable("deepseek model not found")
    if status_code and status_code >= 500:
        return ProviderUnavailable("deepseek service unavailable")
    return ProviderUnavailable(f"deepseek request failed: {exc}")


class DeepSeekLLMProvider(LLMProvider):
    provider_code = LLMProviderCode.DEEPSEEK

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        default_model: str,
        timeout_seconds: int = 60,
        max_retries: int = 2,
        api_format: str = "openai",
    ) -> None:
        if not api_key:
            raise LLMConfigurationError("DEEPSEEK_API_KEY is not configured")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._default_model = default_model
        self._timeout = timeout_seconds
        self._api_format = api_format

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def health_check(self) -> ProviderHealth:
        configured = bool(self._api_key)
        if not configured:
            return ProviderHealth(
                provider="deepseek", mode="DEEPSEEK", available=False,
                healthy=False, configured=False,
                message="DEEPSEEK_API_KEY not configured",
            )
        try:
            with httpx.Client(timeout=min(self._timeout, 10)) as client:
                resp = client.get(
                    f"{self._base_url}/models", headers=self._headers()
                )
            healthy = resp.status_code < 500
            return ProviderHealth(
                provider="deepseek", mode="DEEPSEEK", available=healthy,
                healthy=healthy, configured=True, circuit_state="CLOSED",
                latency_ms=0,
                message=None if healthy else f"deepseek health status {resp.status_code}",
            )
        except httpx.TimeoutException:
            return ProviderHealth(
                provider="deepseek", mode="DEEPSEEK", available=False,
                healthy=False, configured=True, message="health check timed out",
            )

    def list_models(self) -> list[ModelInfo]:
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.get(f"{self._base_url}/models", headers=self._headers())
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
                    provider="deepseek",
                    model_id=item["id"],
                    display_name=item.get("id"),
                    status=LLMModelStatus.ACTIVE,
                    context_window=None,
                    capabilities=[LLMCapability.STRUCTURED_OUTPUT,
                                  LLMCapability.TOKEN_COUNTING],
                    supports_streaming=True,
                    supports_structured_output=True,
                    supports_tools=False,
                    supports_token_counting=True,
                    supports_reasoning=False,
                    supports_vision=False,
                    discovered_at=now,
                    last_verified_at=now,
                    metadata_source="deepseek/models",
                )
            )
        return models

    def get_model(self, model_id: str) -> ModelInfo:
        for m in self.list_models():
            if m.model_id == model_id:
                return m
        raise ModelUnavailable(f"deepseek model not found: {model_id}")

    def count_tokens(self, request: LLMRequest) -> int:
        # DeepSeek does not expose a standalone token endpoint; estimate.
        return max(1, len((request.user_content or "") + (request.system_instructions or "")) // 4)

    def generate(self, request: LLMRequest) -> LLMResponse:
        return self._complete(request)

    def generate_structured(self, request: LLMRequest, response_schema: Any) -> LLMResponse:
        # DeepSeek supports ``response_format={"type": "json_object"}``.
        return self._complete(request, response_schema=response_schema)

    def _complete(self, request: LLMRequest, response_schema: Any = None) -> LLMResponse:
        model_id = request.model_id or self._default_model
        if not model_id:
            raise LLMConfigurationError(
                "no deepseek model configured; set DEEPSEEK_DEFAULT_MODEL or "
                "select one via the router"
            )
        max_tokens = request.max_output_tokens or _DEFAULT_MAX_TOKENS
        payload = to_deepseek_payload(request, model_id, max_tokens)
        if response_schema is not None:
            payload["response_format"] = {"type": "json_object"}
            # Add a strict-JSON instruction via the system message.
            from app.integrations.llm.request_mapper import to_structured_system

            for m in payload["messages"]:
                if m.get("role") == "system":
                    m["content"] = to_structured_system(m["content"], response_schema)
                    break
            else:
                payload["messages"].insert(
                    0, {"role": "system",
                        "content": to_structured_system(None, response_schema)}
                )

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeout("deepseek timed out") from exc
        except httpx.HTTPError as exc:
            raise _map_http_error(exc, None) from exc

        if resp.status_code != 200:
            raise _map_http_error(None, resp.status_code)  # type: ignore[arg-type]
        return from_deepseek_response(request, resp.json(), structured=response_schema is not None)

    def stream(self, request: LLMRequest) -> Iterator[LLMResponse]:
        yield self.generate(request)

    def supports_capability(self, capability: LLMCapability) -> bool:
        if capability == LLMCapability.STREAMING:
            return True
        if capability == LLMCapability.STRUCTURED_OUTPUT:
            return True
        if capability == LLMCapability.TOKEN_COUNTING:
            return True
        return False

    def get_usage(self, response: LLMResponse) -> LLMUsage:
        return LLMUsage(
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cached_tokens=response.cached_tokens,
            cost_amount=response.cost_amount,
            cost_currency=response.cost_currency,
        )
