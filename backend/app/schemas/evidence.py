"""Pydantic schemas for Evidence."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import EvidenceStatus


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    name: str
    status: EvidenceStatus
    note: str | None
    provided_by: str | None
    created_at: datetime
    updated_at: datetime
    version: int


class EvidenceProvide(BaseModel):
    name: str
    provided_by: str | None = None
    note: str | None = None
