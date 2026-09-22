"""LessonCandidate — a controlled-learning record of the difference between an
AI recommendation and the human's final decision (Phase 6).

A lesson is a candidate only: it never updates knowledge directly. It captures
the minimal, anonymized evidence needed to (later) drive a human-approved
knowledge change.
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import (
    CaseType,
    DetectedProblemType,
    HumanAction,
    KnowledgeGapType,
    LessonStatus,
    ProposedChangeType,
    RiskLevel,
    RootCauseCategory,
)


class LessonCandidate(BaseModel):
    __tablename__ = "lesson_candidates"

    lesson_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    source_case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    source_workflow_id: Mapped[int | None] = mapped_column(
        ForeignKey("workflows.id"), nullable=True, index=True
    )
    source_recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey("recommendations.id"), nullable=True, index=True
    )
    source_approval_id: Mapped[int | None] = mapped_column(
        ForeignKey("approvals.id"), nullable=True, index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    case_type: Mapped[CaseType | None] = mapped_column(
        Enum(CaseType, native_enum=False, length=30), nullable=True
    )
    sub_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sop_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_input_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    original_ai_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    human_final_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    human_action: Mapped[HumanAction | None] = mapped_column(
        Enum(HumanAction, native_enum=False, length=40), nullable=True
    )
    human_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    correction_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    difference_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_problem_type: Mapped[DetectedProblemType | None] = mapped_column(
        Enum(DetectedProblemType, native_enum=False, length=50), nullable=True, index=True
    )
    root_cause_category: Mapped[RootCauseCategory | None] = mapped_column(
        Enum(RootCauseCategory, native_enum=False, length=50), nullable=True
    )
    knowledge_gap_type: Mapped[KnowledgeGapType | None] = mapped_column(
        Enum(KnowledgeGapType, native_enum=False, length=50), nullable=True
    )
    proposed_change_type: Mapped[ProposedChangeType | None] = mapped_column(
        Enum(ProposedChangeType, native_enum=False, length=50), nullable=True
    )
    proposed_change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_knowledge_scope: Mapped[str | None] = mapped_column(String(100), nullable=True)
    target_knowledge_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_knowledge_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    evidence_references: Mapped[list | None] = mapped_column(JSON, nullable=True)
    knowledge_references: Mapped[list | None] = mapped_column(JSON, nullable=True)
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, native_enum=False, length=5),
        default=RiskLevel.L1,
        nullable=False,
        index=True,
    )
    severity: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    duplicate_group_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    status: Mapped[LessonStatus] = mapped_column(
        Enum(LessonStatus, native_enum=False, length=40),
        default=LessonStatus.PROPOSED,
        nullable=False,
        index=True,
    )
    review_owner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    merged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LessonCandidate {self.lesson_number} {self.status.value}>"
