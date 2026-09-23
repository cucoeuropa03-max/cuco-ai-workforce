"""LLMBudgetPolicy — an approved spending limit for one budget scope.

Until a real budget is business-approved, ``status`` is
``REQUIRES_BUSINESS_APPROVAL`` and the layer records usage WITHOUT blocking.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class LLMBudgetPolicy(BaseModel):
    __tablename__ = "llm_budget_policies"

    # DAILY / MONTHLY / AGENT / TASK_TYPE
    scope: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    provider: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    task_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    limit_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="EUR")
    # Fractions (0..1) of the limit at which to warn / block.
    warning_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=0.8)
    blocking_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="REQUIRES_BUSINESS_APPROVAL"
    )
    effective_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMBudgetPolicy {self.scope} {self.status}>"
