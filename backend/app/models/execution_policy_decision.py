"""ExecutionPolicyDecision — the result of a policy-engine evaluation."""
from sqlalchemy import Boolean, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ExecutionPolicyDecision(BaseModel):
    __tablename__ = "execution_policy_decisions"

    execution_request_id: Mapped[int] = mapped_column(
        ForeignKey("execution_requests.id"), nullable=False, index=True
    )
    policy_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    blocking_reasons: Mapped[list | None] = mapped_column(JSON, nullable=True)
    checks: Mapped[list | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionPolicyDecision req={self.execution_request_id} passed={self.passed}>"
