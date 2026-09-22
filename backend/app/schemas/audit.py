"""Pydantic schemas for AuditLog."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_type: str
    entity_id: int
    action: str
    before_data: dict | None
    after_data: dict | None
    performed_by: str | None
    timestamp: datetime
    request_id: str | None


class AuditListResponse(BaseModel):
    items: list[AuditRead]
    total: int
