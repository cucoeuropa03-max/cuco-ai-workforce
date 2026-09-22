"""Pydantic schemas for the knowledge domain (queries, scopes, proposals)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    CaseType,
    KnowledgeOperationType,
    KnowledgeQueryStatus,
    RiskLevel,
)
from app.schemas.approval import ApprovalRead
from app.schemas.knowledge_publication import KnowledgePublicationRead
from app.schemas.knowledge_reference import KnowledgeReferenceRead
from app.schemas.weknora import WeKnoraHealthResponse


class KnowledgeQueryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    query_number: str
    case_id: int | None
    agent_id: int | None
    search_text: str
    platform: str | None
    case_type: CaseType | None
    language: str | None
    requested_scopes: list | None
    applied_scopes: list | None
    result_count: int
    status: KnowledgeQueryStatus
    latency_ms: int | None
    error_code: str | None
    created_at: datetime
    updated_at: datetime
    version: int


class KnowledgeQueryListResponse(BaseModel):
    items: list[KnowledgeQueryRead]
    total: int


class KnowledgeScopeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    scope_code: str
    can_search: bool
    can_view_source: bool
    can_propose_change: bool
    can_publish: bool
    created_at: datetime
    updated_at: datetime


class AgentKnowledgeScopeRead(BaseModel):
    """Derived view of one agent's knowledge access (from the scope matrix)."""

    scope_code: str
    display_name: str | None = None
    can_search: bool
    can_view_source: bool
    can_propose_change: bool
    can_publish: bool
    source: str = "scope_matrix"


class CaseKnowledgeResponse(BaseModel):
    queries: list[KnowledgeQueryRead]
    references: list[KnowledgeReferenceRead]
    service_status: WeKnoraHealthResponse


class ChangeProposalRequest(BaseModel):
    case_id: int | None = None
    agent_id: int | None = None
    lesson_reference: str | None = None
    target_scope_code: str = Field(min_length=1, max_length=100)
    operation_type: KnowledgeOperationType = KnowledgeOperationType.CREATE_DRAFT
    title: str = Field(min_length=1, max_length=255)
    change_summary: str = Field(min_length=1, max_length=2000)
    new_content: str | None = None
    risk_level: RiskLevel = RiskLevel.L1
    created_by: str | None = None


class ChangeProposalResponse(BaseModel):
    approval: ApprovalRead
    publication: KnowledgePublicationRead


class KnowledgeCollectionRead(BaseModel):
    """One entry of the logical knowledge scope matrix."""

    local_scope_code: str
    display_name: str | None = None
    external_workspace_id: str | None = None
    external_knowledge_base_id: str | None = None
    allowed_agents: list[str] = Field(default_factory=list)
    allowed_case_types: list[str] = Field(default_factory=list)
    allowed_platforms: list[str] = Field(default_factory=list)
    allowed_languages: list[str] = Field(default_factory=list)
    minimum_status: str | None = None
    searchable: bool = True
    writable: bool = False
    requires_approval: bool = True
    description: str | None = None
    configured: bool = False
