"""Provider registry — holds live provider instances plus their resilience
state (circuit breaker, concurrency, rate limit) and answers health queries.

The registry is built once from trusted configuration and is the ONLY way the
service layer obtains a provider.
"""
from __future__ import annotations

import threading
from functools import lru_cache

from app.core.config import settings
from app.integrations.llm.base_provider import LLMProvider
from app.integrations.llm.circuit_breaker import CircuitBreaker
from app.integrations.llm.models import ProviderHealth
from app.integrations.llm.provider_factory import (
    build_registry_providers,
    default_provider_code,
)
from app.integrations.llm.rate_limit import LLMConcurrencyManager, LLMRateLimitHandler
from app.models.enums import LLMCircuitState, LLMProviderCode


class ProviderRegistry:
    def __init__(self, providers: dict[LLMProviderCode, LLMProvider] | None = None) -> None:
        self._providers = providers if providers is not None else build_registry_providers()
        self._lock = threading.Lock()
        self._circuits: dict[LLMProviderCode, CircuitBreaker] = {
            code: CircuitBreaker(
                failure_threshold=settings.LLM_MAX_RETRIES + 1,
                recovery_timeout=30.0,
                half_open_max_requests=1,
            )
            for code in self._providers
        }
        self._concurrency: dict[LLMProviderCode, LLMConcurrencyManager] = {
            code: LLMConcurrencyManager(settings.LLM_MAX_CONCURRENT_REQUESTS)
            for code in self._providers
        }
        self._rate_limiters: dict[LLMProviderCode, LLMRateLimitHandler] = {
            code: LLMRateLimitHandler()
            for code in self._providers
        }

    def get(self, provider_code: LLMProviderCode) -> LLMProvider | None:
        return self._providers.get(provider_code)

    def get_by_code_str(self, provider_code: str) -> LLMProvider | None:
        try:
            return self._providers.get(LLMProviderCode(provider_code))
        except ValueError:
            return None

    def default(self) -> LLMProvider | None:
        try:
            return self._providers.get(default_provider_code())
        except Exception:
            return self._providers.get(LLMProviderCode.MOCK)

    def list_codes(self) -> list[LLMProviderCode]:
        return list(self._providers.keys())

    def list_health(self) -> list[ProviderHealth]:
        return [self.health(code) for code in self._providers]

    def health(self, provider_code: LLMProviderCode) -> ProviderHealth:
        provider = self._providers.get(provider_code)
        if provider is None:
            return ProviderHealth(
                provider=provider_code.value, mode="UNAVAILABLE", available=False,
                healthy=False, configured=False, message="provider not configured",
            )
        health = provider.health_check()
        circuit = self._circuits.get(provider_code)
        if circuit is not None:
            health.circuit_state = circuit.state.value
            if circuit.state == LLMCircuitState.OPEN:
                health.available = False
                health.healthy = False
        return health

    def circuit_state(self, provider_code: LLMProviderCode) -> LLMCircuitState:
        circuit = self._circuits.get(provider_code)
        return circuit.state if circuit else LLMCircuitState.CLOSED

    def allow_request(self, provider_code: LLMProviderCode) -> bool:
        circuit = self._circuits.get(provider_code)
        if circuit is None:
            return False
        if not circuit.allow_request():
            return False
        concurrency = self._concurrency.get(provider_code)
        if concurrency is not None and not concurrency.acquire():
            return False
        limiter = self._rate_limiters.get(provider_code)
        if limiter is not None and not limiter.acquire():
            return False
        return True

    def record_success(self, provider_code: LLMProviderCode) -> None:
        circuit = self._circuits.get(provider_code)
        if circuit is not None:
            circuit.record_success()

    def record_failure(self, provider_code: LLMProviderCode) -> None:
        circuit = self._circuits.get(provider_code)
        if circuit is not None:
            circuit.record_failure()

    def open_circuit_count(self) -> int:
        return sum(
            1 for c in self._circuits.values() if c.state == LLMCircuitState.OPEN
        )


@lru_cache
def get_provider_registry() -> ProviderRegistry:
    return ProviderRegistry()
