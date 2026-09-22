"""LessonCandidate — a proposed knowledge lesson, created when a human modifies
a recommendation. It is a candidate only: it never updates knowledge directly.
"""
from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import LessonCandidateStatus


class LessonCandidate(BaseModel):
    __tablename__ = "lesson_candidates"

    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey("recommendations.id"), nullable=True, index=True
    )
    human_modification: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_change: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_scope_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[LessonCandidateStatus] = mapped_column(
        Enum(LessonCandidateStatus, native_enum=False, length=30),
        default=LessonCandidateStatus.PENDING,
        nullable=False,
    )
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LessonCandidate case={self.case_id} {self.status.value}>"
