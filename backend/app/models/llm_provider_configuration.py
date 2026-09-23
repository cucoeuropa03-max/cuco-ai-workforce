"""LLMProviderConfiguration — per-provider runtime configuration.

The API key is intentionally ABSENT from this table. Only non-secret
configuration and health state are persisted; secrets live in backend env vars.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LLMCircuitState


class LLMProviderConfiguration(BaseModel):
    __tablename__ = "llm_provider_configurations"

    provider_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="MOCK")
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="UNKNOWN")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    circuit_state: Mapped[LLMCircuitState] = mapped_column(
        Enum(LLMCircuitState, native_enum=False, length=20),
        default=LLMCircuitState.CLOSED,
        nullable=False,
    )
    last_health_check_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_success_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMProviderConfiguration {self.provider_code} enabled={self.enabled}>"
