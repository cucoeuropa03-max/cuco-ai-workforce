"""LLM layer health summary for the dashboard and health endpoints."""
from __future__ import annotations

from pydantic import BaseModel

from app.integrations.llm.provider_registry import ProviderRegistry


class LLMHealthSummary(BaseModel):
    providers: list[dict]
    open_circuit_count: int = 0
    total_providers: int = 0
    healthy_providers: int = 0


def summarize_health(registry: ProviderRegistry) -> LLMHealthSummary:
    healths = registry.list_health()
    healthy = sum(1 for h in healths if h.healthy and h.available)
    return LLMHealthSummary(
        providers=[h.model_dump() for h in healths],
        open_circuit_count=registry.open_circuit_count(),
        total_providers=len(healths),
        healthy_providers=healthy,
    )
