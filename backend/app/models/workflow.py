"""Workflow — the rule-based workflow run for a single case (Phase 5).

A workflow tracks the Phase 5 ``WorkflowState`` and SLA/escalation metadata. It
coexists with the Phase 1 ``CaseStatus``: the Case Engine still owns the raw
case status, while the Workflow Engine owns this workflow-level state.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import SLALevel, WorkflowState


class Workflow(BaseModel):
    __tablename__ = "workflows"

    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), unique=True, nullable=False, index=True
    )
    current_state: Mapped[WorkflowState] = mapped_column(
        Enum(WorkflowState, native_enum=False, length=40),
        default=WorkflowState.NEW,
        nullable=False,
    )
    assigned_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    escalation_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    escalation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sla_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_level: Mapped[SLALevel] = mapped_column(
        Enum(SLALevel, native_enum=False, length=20),
        default=SLALevel.NONE,
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Workflow case={self.case_id} {self.current_state.value}>"
