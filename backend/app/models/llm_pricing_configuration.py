"""LLMPricingConfiguration — versioned model pricing (administrator maintained).

Prices are per 1M tokens, carry effective dates, and are never hardcoded in
business logic. ``version`` from BaseModel provides optimistic concurrency; a
new price is a new row with a new ``effective_from``.
"""
from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class LLMPricingConfiguration(BaseModel):
    __tablename__ = "llm_pricing_configurations"

    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    input_price_per_1m: Mapped[float | None] = mapped_column(Float, nullable=True)
    output_price_per_1m: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="EUR")
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMPricingConfiguration {self.provider}/{self.model_id}>"
