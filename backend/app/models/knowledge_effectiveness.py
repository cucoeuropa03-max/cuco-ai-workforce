"""KnowledgeEffectiveness — whether a knowledge update reduced recurrence.

Based only on database records; returns INSUFFICIENT_DATA when there is not
enough case history to draw a conclusion. Never fabricates effectiveness.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import DetectedProblemType, EffectivenessStatus


class KnowledgeEffectiveness(BaseModel):
    __tablename__ = "knowledge_effectiveness"

    publication_id: Mapped[int | None] = mapped_column(
        ForeignKey("knowledge_publications.id"), nullable=True, index=True
    )
    knowledge_scope: Mapped[str | None] = mapped_column(String(100), nullable=True)
    knowledge_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    problem_type: Mapped[DetectedProblemType | None] = mapped_column(
        Enum(DetectedProblemType, native_enum=False, length=50), nullable=True
    )
    evaluation_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evaluation_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cases_before_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    errors_before_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cases_after_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    errors_after_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recurrence_delta: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[EffectivenessStatus] = mapped_column(
        Enum(EffectivenessStatus, native_enum=False, length=30),
        default=EffectivenessStatus.PENDING,
        nullable=False,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgeEffectiveness {self.id} {self.status.value}>"
