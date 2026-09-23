"""OperationalMemory — recent operations, risks, patterns (not WeKnora).

WeKnora holds approved knowledge; operational memory holds recent, short-lived
operational context (open risks, recurring patterns, recent changes/failures/
successes). Retention is configurable.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import OperationalMemoryKind


class OperationalMemory(BaseModel):
    __tablename__ = "operational_memories"

    memory_kind: Mapped[OperationalMemoryKind] = mapped_column(
        Enum(OperationalMemoryKind, native_enum=False, length=30), nullable=False, index=True
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_case_id: Mapped[int | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OperationalMemory {self.memory_kind.value} {self.subject}>"
