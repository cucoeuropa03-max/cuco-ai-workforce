"""WorkflowEvent — append-only timeline of workflow transitions (Phase 5)."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.enums import WorkflowEventType, WorkflowState


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        ForeignKey("workflows.id"), nullable=False, index=True
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    event_type: Mapped[WorkflowEventType] = mapped_column(
        Enum(WorkflowEventType, native_enum=False, length=40), nullable=False
    )
    from_state: Mapped[WorkflowState | None] = mapped_column(
        Enum(WorkflowState, native_enum=False, length=40), nullable=True
    )
    to_state: Mapped[WorkflowState | None] = mapped_column(
        Enum(WorkflowState, native_enum=False, length=40), nullable=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    performed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<WorkflowEvent {self.event_type.value} case={self.case_id}>"
