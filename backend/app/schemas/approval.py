"""Pydantic schemas for Approval."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApprovalStatus, ApprovalType, CasePriority, RiskLevel


class ApprovalCreate(BaseModel):
    approval_type: ApprovalType
    title: str = Field(min_length=1, max_length=255)
    summary: str | None = None
    description: str | None = None
    case_id: int | None = None
    created_by: str | None = None
    created_by_agent: str | None = None
    assigned_reviewer: str | None = None
    risk_level: RiskLevel = RiskLevel.L1
    priority: CasePriority = CasePriority.NORMAL
    amount: float | None = None
    currency: str = "EUR"
    expires_at: datetime | None = None
    payload: dict = Field(default_factory=dict)


class ApprovalDecision(BaseModel):
    actor_type: str = "human"
    comment: str | None = None
    reviewer: str | None = None


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    approval_number: str
    approval_type: ApprovalType
    title: str
    summary: str | None
    description: str | None
    case_id: int | None
    created_by: str | None
    created_by_agent: str | None
    assigned_reviewer: str | None
    status: ApprovalStatus
    risk_level: RiskLevel
    priority: CasePriority
    amount: float | None
    currency: str
    decision: str | None
    decision_comment: str | None
    requested_at: datetime
    approved_at: datetime | None
    rejected_at: datetime | None
    expires_at: datetime | None
    payload: dict | None
    created_at: datetime
    updated_at: datetime
    version: int


class ApprovalListResponse(BaseModel):
    items: list[ApprovalRead]
    total: int
