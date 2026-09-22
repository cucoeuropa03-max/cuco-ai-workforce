"""Pydantic schemas for KnowledgePublication."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import KnowledgeOperationType, KnowledgePublicationStatus


class KnowledgePublicationCreate(BaseModel):
    approval_id: int
    actor_type: str = "human"
    published_by: str | None = None


class KnowledgePublicationRetry(BaseModel):
    actor_type: str = "human"
    published_by: str | None = None


class KnowledgePublicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    publication_number: str
    approval_id: int | None
    lesson_reference: str | None
    target_scope_code: str
    operation_type: KnowledgeOperationType
    payload_hash: str | None
    external_operation_id: str | None
    status: KnowledgePublicationStatus
    requested_by: str | None
    published_by: str | None
    requested_at: datetime
    published_at: datetime | None
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    version: int
