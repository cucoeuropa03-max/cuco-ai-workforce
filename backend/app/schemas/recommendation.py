"""Pydantic schemas for Recommendation."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import RecommendationStatus, RiskLevel


class RecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    agent_id: int | None
    recommendation: str
    confidence: float
    risk_level: RiskLevel
    knowledge_refs: list | None
    status: RecommendationStatus
    created_by: str | None
    decided_by: str | None
    decided_at: datetime | None
    created_at: datetime
    updated_at: datetime
    version: int


class RecommendationSubmit(BaseModel):
    recommendation: str
    confidence: float = 0.0
    risk_level: RiskLevel = RiskLevel.L1
    knowledge_refs: list | None = None
    actor: str | None = None


class RecommendationDecision(BaseModel):
    status: RecommendationStatus
    decided_by: str | None = None
    human_modification: str | None = None
    target_scope_code: str | None = None
    actor_type: str = "human"
