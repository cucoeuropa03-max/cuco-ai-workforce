"""Cost calculation from versioned pricing configuration.

When no active price is configured for a model the cost is None (UNKNOWN) — it
is never fabricated from a guess.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.llm.models import LLMUsage
from app.repositories.llm import LLMPricingRepository


class CostCalculator:
    def __init__(self, pricing_repo: LLMPricingRepository | None = None) -> None:
        self._pricing = pricing_repo or LLMPricingRepository()

    def calculate(
        self,
        db: Session,
        *,
        provider: str,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
    ) -> tuple[float | None, str]:
        """Return (cost, currency). Cost is None when no price is configured."""
        pricing = self._pricing.get_active(db, provider, model_id)
        if pricing is None:
            return None, "EUR"
        cost = 0.0
        if pricing.input_price_per_1m is not None:
            cost += (input_tokens / 1_000_000) * pricing.input_price_per_1m
        if pricing.output_price_per_1m is not None:
            cost += (output_tokens / 1_000_000) * pricing.output_price_per_1m
        return round(cost, 6), pricing.currency

    def attach_cost(self, db: Session, provider: str, model_id: str,
                    usage: LLMUsage) -> LLMUsage:
        cost, currency = self.calculate(
            db, provider=provider, model_id=model_id,
            input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
        )
        usage.cost_amount = cost
        usage.cost_currency = currency
        return usage
