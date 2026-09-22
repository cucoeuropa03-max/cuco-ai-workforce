"""Pydantic schemas for LessonCandidate (Phase 6)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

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


class LessonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lesson_number: str
    source_case_id: int
    source_workflow_id: int | None
    source_recommendation_id: int | None
    source_approval_id: int | None
    agent_id: int | None
    platform: str | None
    case_type: CaseType | None
    sub_type: str | None
    sop_code: str | None
    title: str
    summary: str | None
    original_input_snapshot: dict | None
    original_ai_output: str | None
    human_final_output: str | None
    human_action: HumanAction | None
    human_feedback: str | None
    correction_reason: str | None
    difference_summary: str | None
    detected_problem_type: DetectedProblemType | None
    root_cause_category: RootCauseCategory | None
    knowledge_gap_type: KnowledgeGapType | None
    proposed_change_type: ProposedChangeType | None
    proposed_change_summary: str | None
    proposed_content: str | None
    target_knowledge_scope: str | None
    target_knowledge_id: str | None
    target_knowledge_version: str | None
    evidence_references: list | None
    knowledge_references: list | None
    risk_level: RiskLevel
    severity: str | None
    confidence: float
    occurrence_count: int
    duplicate_group_id: str | None
    status: LessonStatus
    review_owner: str | None
    review_comment: str | None
    reviewed_at: datetime | None
    approved_at: datetime | None
    rejected_at: datetime | None
    merged_at: datetime | None
    created_at: datetime
    updated_at: datetime
    version: int


class LessonListResponse(BaseModel):
    items: list[LessonRead]
    total: int


class LessonGenerateRequest(BaseModel):
    agent_id: int | None = None
    human_action: HumanAction
    human_feedback: str | None = None
    human_final_output: str | None = None
    correction_reason: str | None = None
    problem_type_hint: DetectedProblemType | None = None
    sop_code: str | None = None
    target_scope: str | None = None


class LessonGenerateResponse(BaseModel):
    kind: str  # "lesson" | "positive_example"
    lesson: LessonRead | None = None
    difference_summary: str | None = None
    problem_type: DetectedProblemType | None = None
