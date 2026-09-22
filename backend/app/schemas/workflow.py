"""Pydantic schemas for the Workflow Engine."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import SLALevel, WorkflowEventType, WorkflowState
from app.schemas.evidence import EvidenceRead
from app.schemas.lesson_candidate import LessonCandidateRead
from app.schemas.recommendation import RecommendationRead


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    current_state: WorkflowState
    assigned_agent: str | None
    escalation_level: int
    escalation_reason: str | None
    sla_due_at: datetime | None
    sla_level: SLALevel
    started_at: datetime
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    version: int


class WorkflowListResponse(BaseModel):
    items: list[WorkflowRead]
    total: int


class WorkflowEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workflow_id: int
    case_id: int
    event_type: WorkflowEventType
    from_state: WorkflowState | None
    to_state: WorkflowState | None
    description: str | None
    data: dict | None
    performed_by: str | None
    timestamp: datetime


class WorkflowDetailResponse(BaseModel):
    workflow: WorkflowRead
    events: list[WorkflowEventRead]
    evidence: list[EvidenceRead]
    recommendation: RecommendationRead | None
    lesson_candidates: list[LessonCandidateRead]


class WorkflowStart(BaseModel):
    case_id: int


class WorkflowTransition(BaseModel):
    to_state: WorkflowState
    actor: str | None = None
    description: str | None = None


class WorkflowEscalate(BaseModel):
    reason: str = Field(min_length=1)
    actor: str | None = None


class WorkflowKnowledgeReview(BaseModel):
    query: str = Field(min_length=1)
    actor: str | None = None


class WorkflowDecision(BaseModel):
    decision: str  # "approve" | "reject"
    actor_type: str = "human"
    comment: str | None = None


class WorkflowActor(BaseModel):
    actor: str | None = None
