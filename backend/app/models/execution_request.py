"""ExecutionRequest — the lifecycle object of a governed execution."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import (
    ExecutionChannel,
    ExecutionMaturityLevel,
    ExecutionRequestStatus,
    RiskLevel,
)


class ExecutionRequest(BaseModel):
    __tablename__ = "execution_requests"

    execution_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    workflow_id: Mapped[int | None] = mapped_column(ForeignKey("workflows.id"), nullable=True, index=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"), nullable=True, index=True)
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approvals.id"), nullable=True, index=True)
    requested_by_agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True, index=True)
    requested_by_human_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    action_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    execution_channel: Mapped[ExecutionChannel] = mapped_column(
        Enum(ExecutionChannel, native_enum=False, length=20), default=ExecutionChannel.BROWSER, nullable=False
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5), default=RiskLevel.L1, nullable=False
    )
    execution_mode: Mapped[str] = mapped_column(String(20), default="MOCK", nullable=False)
    maturity_level: Mapped[ExecutionMaturityLevel] = mapped_column(
        Enum(ExecutionMaturityLevel, native_enum=False, length=40),
        default=ExecutionMaturityLevel.LEVEL_1_OBSERVE,
        nullable=False,
    )
    target_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    input_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    input_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    policy_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    action_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[ExecutionRequestStatus] = mapped_column(
        Enum(ExecutionRequestStatus, native_enum=False, length=40),
        default=ExecutionRequestStatus.DRAFT,
        nullable=False,
    )
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ExecutionRequest {self.execution_number} {self.status.value}>"
