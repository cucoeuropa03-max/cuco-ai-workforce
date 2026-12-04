"""Data models for the WeKnora client contract.

These are internal integration models — NOT API schemas. They define the
assumed WeKnora contract so that API, MCP and Mock clients share one shape.
"""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import KnowledgeStatus


class Workspace(BaseModel):
    workspace_id: str
    name: str
    description: str | None = None


class KnowledgeBase(BaseModel):
    knowledge_base_id: str
    workspace_id: str | None = None
    name: str
    description: str | None = None
    document_count: int | None = None
    scope_code: str | None = None


class SearchRequest(BaseModel):
    query: str
    knowledge_base_ids: list[str] = Field(default_factory=list)
    workspace_id: str | None = None
    max_results: int = 10
    include_sources: bool = True
    platform: str | None = None
    case_type: str | None = None
    language: str | None = None


class KnowledgeHit(BaseModel):
    """A normalized search hit carrying the 18 metadata fields from the spec.

    Missing fields map to ``None`` / ``UNKNOWN`` — never invented.
    """

    external_knowledge_id: str
    external_knowledge_base_id: str
    external_workspace_id: str | None = None
    title: str
    category: str | None = None
    scope_code: str | None = None
    platform: str | None = None
    case_type: str | None = None
    language: str | None = None
    version: str | None = None
    status: KnowledgeStatus = KnowledgeStatus.UNKNOWN
    effective_date: datetime | None = None
    expiry_date: datetime | None = None
    owner: str | None = None
    approved_by: str | None = None
    source_url: str | None = None
    source_type: str | None = None
    tags: list[str] = Field(default_factory=list)
    content_hash: str | None = None
    last_synced_at: datetime | None = None
    quoted_text: str = ""
    relevance_score: float = 0.0
    conflicting: bool = False


class SearchResponse(BaseModel):
    hits: list[KnowledgeHit] = Field(default_factory=list)
    total: int = 0
    raw: dict[str, Any] = Field(default_factory=dict)


class KnowledgeItem(BaseModel):
    external_knowledge_id: str
    title: str
    content: str = ""
    scope_code: str | None = None
    version: str | None = None
    status: KnowledgeStatus = KnowledgeStatus.UNKNOWN
    source_url: str | None = None


class SourceReference(BaseModel):
    reference_id: str
    knowledge_id: str
    source_url: str | None = None
    source_type: str | None = None
    quoted_text: str = ""


class DraftRequest(BaseModel):
    target_scope_code: str
    title: str
    content: str
    payload_hash: str
    lesson_reference: str | None = None
    author: str | None = None


class PublishRequest(BaseModel):
    target_scope_code: str
    title: str
    content: str
    payload_hash: str
    external_knowledge_id: str | None = None
    lesson_reference: str | None = None
    published_by: str | None = None


class ManualKnowledgeRequest(BaseModel):
    """A human-approved Q&A note written into a WeKnora knowledge base."""

    knowledge_base_id: str
    title: str
    content: str
    status: str = "publish"  # draft | publish
    channel: str = "api"


class OperationResult(BaseModel):
    operation_id: str
    status: str  # SUCCEEDED / FAILED / PENDING
    external_knowledge_id: str | None = None
    message: str | None = None


class OperationStatus(BaseModel):
    operation_id: str
    status: str
    external_knowledge_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
