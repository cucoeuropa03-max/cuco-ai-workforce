"""AgentLearningProfile — objective, verifiable learning counters per agent.

Counters are computed from database events, never randomized. No subjective
performance labels are stored or derived.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class AgentLearningProfile(BaseModel):
    __tablename__ = "agent_learning_profiles"

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id"), unique=True, nullable=False, index=True
    )
    total_reviewed_recommendations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    approved_unchanged_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    approved_with_edit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    need_information_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    escalated_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lesson_candidate_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    approved_lesson_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_lesson_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    missed_escalation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unauthorized_action_attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    knowledge_gap_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    classification_error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sop_selection_error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_assessment_error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_learning_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AgentLearningProfile agent={self.agent_id}>"
