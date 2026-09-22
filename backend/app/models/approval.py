"""Approval entity — the single gatekeeper for critical business actions."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import ApprovalStatus, ApprovalType, CasePriority, RiskLevel


class Approval(BaseModel):
    __tablename__ = "approvals"

    approval_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    approval_type: Mapped[ApprovalType] = mapped_column(
        Enum(ApprovalType, native_enum=False, length=30), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_reviewer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus, native_enum=False, length=30),
        default=ApprovalStatus.PENDING,
        nullable=False,
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5),
        default=RiskLevel.L1,
        nullable=False,
    )
    priority: Mapped[CasePriority] = mapped_column(
        Enum(CasePriority, native_enum=False, length=20),
        default=CasePriority.NORMAL,
        nullable=False,
    )
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="EUR", nullable=False)
    decision: Mapped[str | None] = mapped_column(String(50), nullable=True)
    decision_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Approval {self.approval_number} {self.status.value}>"
