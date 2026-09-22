"""Pydantic schemas for the knowledge search flow."""
from pydantic import BaseModel, Field

from app.models.enums import KnowledgeQueryStatus, KnowledgeStatus
from app.schemas.knowledge_reference import KnowledgeReferenceRead


class KnowledgeSearchRequest(BaseModel):
    case_id: int | None = None
    agent_id: int | None = None
    original_question: str = Field(min_length=1, max_length=2000)
    platform: str | None = None
    case_type: str | None = None
    language: str | None = None
    allowed_scopes: list[str] = Field(default_factory=list)
    max_results: int = Field(default=10, ge=1, le=50)
    include_sources: bool = True


class KnowledgeHitRead(BaseModel):
    """A knowledge result returned to the client (sources, version, snippet)."""

    external_knowledge_id: str
    external_knowledge_base_id: str
    title: str
    scope_code: str | None
    version: str | None
    status: KnowledgeStatus
    source_url: str | None
    source_type: str | None
    quoted_text: str
    relevance_score: float
    conflicting: bool = False


class KnowledgeSearchResult(BaseModel):
    status: KnowledgeQueryStatus
    message: str | None = None
    query_id: int
    query_number: str
    applied_scopes: list[str] = Field(default_factory=list)
    hits: list[KnowledgeHitRead] = Field(default_factory=list)
    references: list[KnowledgeReferenceRead] = Field(default_factory=list)
    latency_ms: int | None = None
