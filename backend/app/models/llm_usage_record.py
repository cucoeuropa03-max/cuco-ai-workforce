"""LLMUsageRecord — token + cost accounting for one provider call.

Cost is computed from versioned pricing configuration; when no price is
configured ``estimated_cost`` stays None (never a fabricated number).
"""
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LLMUsageStatus


class LLMUsageRecord(BaseModel):
    __tablename__ = "llm_usage_records"

    request_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    trace_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    task_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cached_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="EUR")
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[LLMUsageStatus] = mapped_column(
        Enum(LLMUsageStatus, native_enum=False, length=20),
        default=LLMUsageStatus.SUCCESS,
        nullable=False,
    )
    fallback_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMUsageRecord {self.provider}/{self.model_id} {self.status.value}>"
