"""AgentActivity — the Agent Office activity feed (Phase 7)."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import AgentActivityType


class AgentActivity(BaseModel):
    __tablename__ = "agent_activities"

    agent_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True, index=True)
    agent_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    activity_type: Mapped[AgentActivityType] = mapped_column(
        Enum(AgentActivityType, native_enum=False, length=40), nullable=False, index=True
    )
    case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    external_activity_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AgentActivity {self.id} {self.activity_type.value}>"
