"""Pydantic schemas for KnowledgeEffectiveness."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DetectedProblemType, EffectivenessStatus


class KnowledgeEffectivenessRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    publication_id: int | None
    knowledge_scope: str | None
    knowledge_version: str | None
    problem_type: DetectedProblemType | None
    evaluation_start_at: datetime | None
    evaluation_end_at: datetime | None
    cases_before_count: int
    errors_before_count: int
    cases_after_count: int
    errors_after_count: int
    recurrence_delta: int
    status: EffectivenessStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class KnowledgeEffectivenessListResponse(BaseModel):
    items: list[KnowledgeEffectivenessRead]
    total: int
