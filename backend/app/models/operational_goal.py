"""OperationalGoal — a business objective owned by the AI COO."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import OperationalGoalStatus


class OperationalGoal(BaseModel):
    __tablename__ = "operational_goals"

    goal_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    goal_owner: Mapped[str | None] = mapped_column(String(100), nullable=True)  # agent code
    supporting_agents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    target_metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    current_metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[OperationalGoalStatus] = mapped_column(
        Enum(OperationalGoalStatus, native_enum=False, length=20),
        default=OperationalGoalStatus.NEW,
        nullable=False,
    )
    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OperationalGoal {self.goal_code} {self.status.value}>"
