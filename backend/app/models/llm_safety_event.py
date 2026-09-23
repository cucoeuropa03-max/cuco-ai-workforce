"""LLMSafetyEvent — a governed safety/security incident detected by the LLM layer.

``payload`` is always sanitized (PII redacted) before persistence; never raw
provider output.
"""
from sqlalchemy import Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LLMSafetyEventType


class LLMSafetyEvent(BaseModel):
    __tablename__ = "llm_safety_events"

    trace_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    event_type: Mapped[LLMSafetyEventType] = mapped_column(
        Enum(LLMSafetyEventType, native_enum=False, length=40), nullable=False, index=True
    )
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="HIGH")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LLMSafetyEvent {self.event_type.value}>"
