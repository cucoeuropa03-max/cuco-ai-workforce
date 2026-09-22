"""Pydantic schemas for Case."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CasePriority, CaseStatus, CaseType, RiskLevel


class CaseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    platform: str | None = None
    case_type: CaseType = CaseType.OTHER
    risk_level: RiskLevel = RiskLevel.L1
    priority: CasePriority = CasePriority.NORMAL
    owner: str | None = None
    assigned_agent: str | None = None
    created_by: str | None = None


class CaseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    platform: str | None = None
    case_type: CaseType | None = None
    risk_level: RiskLevel | None = None
    status: CaseStatus | None = None
    priority: CasePriority | None = None
    owner: str | None = None
    assigned_agent: str | None = None


class CaseAssign(BaseModel):
    assigned_agent: str | None = None
    owner: str | None = None


class CaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_number: str
    title: str
    description: str | None
    platform: str | None
    case_type: CaseType
    risk_level: RiskLevel
    status: CaseStatus
    priority: CasePriority
    owner: str | None
    assigned_agent: str | None
    created_by: str | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    version: int


class CaseListResponse(BaseModel):
    items: list[CaseRead]
    total: int
