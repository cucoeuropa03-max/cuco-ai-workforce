"""Pydantic schemas for KnowledgeChangeProposal."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import KnowledgeProposalStatus, ProposedChangeType, RiskLevel


class KnowledgeChangeProposalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    proposal_number: str
    source_lesson_id: int | None
    source_case_id: int | None
    proposed_by_agent_id: int | None
    proposal_type: ProposedChangeType
    target_scope_code: str
    target_external_knowledge_id: str | None
    target_version: str | None
    title: str
    current_content_summary: str | None
    proposed_content: str | None
    change_summary: str | None
    business_reason: str | None
    evidence_references: list | None
    affected_sop_codes: list | None
    affected_platforms: list | None
    risk_level: RiskLevel
    status: KnowledgeProposalStatus
    payload_hash: str | None
    approval_id: int | None
    publication_id: int | None
    submitted_at: datetime | None
    approved_at: datetime | None
    rejected_at: datetime | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    version: int


class KnowledgeChangeProposalListResponse(BaseModel):
    items: list[KnowledgeChangeProposalRead]
    total: int


class KnowledgeChangeProposalCreate(BaseModel):
    source_lesson_id: int | None = None
    proposal_type: ProposedChangeType = ProposedChangeType.NO_KNOWLEDGE_CHANGE
    target_scope_code: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    proposed_content: str | None = None
    change_summary: str | None = None
    business_reason: str | None = None
    affected_sop_codes: list | None = None
    affected_platforms: list | None = None
    risk_level: RiskLevel = RiskLevel.L1
    proposed_by_agent_id: int | None = None


class KnowledgeChangeProposalUpdate(BaseModel):
    title: str | None = None
    proposed_content: str | None = None
    change_summary: str | None = None
    business_reason: str | None = None
    target_scope_code: str | None = None
    risk_level: RiskLevel | None = None


class ProposalSubmit(BaseModel):
    actor_type: str = "human"
    comment: str | None = None
