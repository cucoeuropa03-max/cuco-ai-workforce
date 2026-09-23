"""LLMModelConfiguration — a discovered/configured model and its routing rules.

Tier fields (quality/cost/latency) are set by an administrator or from explicit
provider data — never guessed from subjective impression. ``allowed_agents`` and
``allowed_task_types`` are JSON lists; empty/None means "not restricted".
"""
from sqlalchemy import Boolean, Enum, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import (
    ModelCostTier,
    ModelLatencyTier,
    ModelQualityTier,
)


class LLMModelConfiguration(BaseModel):
    __tablename__ = "llm_model_configurations"

    provider_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allowed_agents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    allowed_task_types: Mapped[list | None] = mapped_column(JSON, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quality_tier: Mapped[ModelQualityTier | None] = mapped_column(
        Enum(ModelQualityTier, native_enum=False, length=20), nullable=True
    )
    cost_tier: Mapped[ModelCostTier | None] = mapped_column(
        Enum(ModelCostTier, native_enum=False, length=20), nullable=True
    )
    latency_tier: Mapped[ModelLatencyTier | None] = mapped_column(
        Enum(ModelLatencyTier, native_enum=False, length=20), nullable=True
    )
    max_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    supports_structured_output: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    supports_tools: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    supports_streaming: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fallback_model_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    configuration: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMModelConfiguration {self.provider_code}/{self.model_id}>"
