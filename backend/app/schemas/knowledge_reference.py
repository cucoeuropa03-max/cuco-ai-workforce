"""Pydantic schemas for KnowledgeReference."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import KnowledgeStatus


class KnowledgeReferenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int | None
    agent_id: int | None
    query_id: int | None
    external_knowledge_id: str
    external_knowledge_base_id: str | None
    title: str
    scope_code: str | None
    knowledge_version: str | None
    knowledge_status: KnowledgeStatus
    source_url: str | None
    source_type: str | None
    quoted_text: str | None
    relevance_score: float
    content_hash: str | None
    retrieved_at: datetime
    created_at: datetime
    updated_at: datetime
    version: int


class KnowledgeReferenceListResponse(BaseModel):
    items: list[KnowledgeReferenceRead]
    total: int
