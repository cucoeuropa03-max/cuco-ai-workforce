"""Model discovery — reconcile provider model lists into the registry (DB).

Discovery is dynamic: providers are queried for their current model list, and
the result is upserted into ``llm_model_configurations``. Metadata is cached;
``refresh`` forces a re-discovery. On failure the last good cache is kept; when
there is no cache the provider is marked unavailable. A failed discovery never
fabricates a model.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.integrations.llm.exceptions import ProviderUnavailable
from app.integrations.llm.provider_registry import ProviderRegistry
from app.models.enums import LLMProviderCode
from app.repositories.llm import (
    LLMModelConfigurationRepository,
    LLMProviderConfigurationRepository,
)


class DiscoveryResult(BaseModel):
    provider: str
    discovered: list[dict[str, Any]] = []
    failed: bool = False
    from_cache: bool = False
    error: str | None = None


class ModelDiscoveryService:
    def __init__(
        self,
        registry: ProviderRegistry | None = None,
        model_repo: LLMModelConfigurationRepository | None = None,
        provider_repo: LLMProviderConfigurationRepository | None = None,
    ) -> None:
        from app.integrations.llm.provider_registry import get_provider_registry

        self._registry = registry or get_provider_registry()
        self._models = model_repo or LLMModelConfigurationRepository()
        self._providers = provider_repo or LLMProviderConfigurationRepository()

    def discover(self, db: Session, provider_code: LLMProviderCode) -> DiscoveryResult:
        provider = self._registry.get(provider_code)
        if provider is None:
            return DiscoveryResult(provider=provider_code.value, failed=True,
                                   error="provider not configured")

        try:
            models = provider.list_models()
        except Exception as exc:  # noqa: BLE001 — keep last good cache
            cached = self._models.list_by_provider(db, provider_code.value)
            if cached:
                self._mark(db, provider_code, status="DEGRADED",
                           error=type(exc).__name__)
                return DiscoveryResult(
                    provider=provider_code.value, failed=True, from_cache=True,
                    error=str(exc),
                    discovered=[self._serialize(m) for m in cached],
                )
            self._mark(db, provider_code, status="UNAVAILABLE",
                       error=type(exc).__name__)
            return DiscoveryResult(provider=provider_code.value, failed=True,
                                   error=str(exc))

        now = datetime.now(timezone.utc)
        rows = []
        for info in models:
            row = self._models.upsert(
                db,
                provider_code.value,
                info.model_id,
                display_name=info.display_name,
                enabled=True,
                quality_tier=info.quality_tier,
                cost_tier=info.cost_tier,
                latency_tier=info.latency_tier,
                supports_structured_output=info.supports_structured_output,
                supports_tools=info.supports_tools,
                supports_streaming=info.supports_streaming,
                max_input_tokens=info.context_window,
            )
            rows.append(row)
        self._mark(db, provider_code, status="ACTIVE", error=None,
                   last_success_at=now, last_health_check_at=now)
        return DiscoveryResult(
            provider=provider_code.value,
            discovered=[self._serialize(m) for m in rows],
        )

    def refresh(self, db: Session, provider_code: LLMProviderCode) -> DiscoveryResult:
        return self.discover(db, provider_code)

    def _mark(
        self,
        db: Session,
        provider_code: LLMProviderCode,
        *,
        status: str,
        error: str | None,
        last_success_at: datetime | None = None,
        last_health_check_at: datetime | None = None,
    ) -> None:
        fields: dict[str, Any] = {
            "status": status,
            "last_health_check_at": last_health_check_at or datetime.now(timezone.utc),
        }
        if error is not None:
            fields["last_error_code"] = error
        if last_success_at is not None:
            fields["last_success_at"] = last_success_at
        self._providers.upsert(db, provider_code.value, **fields)

    @staticmethod
    def _serialize(model) -> dict[str, Any]:
        def _v(x) -> Any:
            return x.value if hasattr(x, "value") else x

        return {
            "id": model.id,
            "provider_code": model.provider_code,
            "model_id": model.model_id,
            "display_name": model.display_name,
            "enabled": model.enabled,
            "quality_tier": _v(model.quality_tier),
            "cost_tier": _v(model.cost_tier),
            "latency_tier": _v(model.latency_tier),
        }
