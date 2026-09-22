"""Pydantic schemas for LessonCandidate."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import LessonCandidateStatus


class LessonCandidateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    recommendation_id: int | None
    human_modification: str | None
    proposed_change: str | None
    target_scope_code: str | None
    status: LessonCandidateStatus
    created_by: str | None
    created_at: datetime
    updated_at: datetime
    version: int


class LessonCandidateListResponse(BaseModel):
    items: list[LessonCandidateRead]
    total: int
