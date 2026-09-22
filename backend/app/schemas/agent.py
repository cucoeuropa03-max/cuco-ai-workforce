"""Pydantic schemas for AI employees (agents)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import AgentEventType, AgentMode, AgentStatus


class AgentStatusUpdate(BaseModel):
    status: AgentStatus


class PermissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    permission_code: str
    name: str
    description: str | None


class AgentCapabilitiesResponse(BaseModel):
    responsibilities: list = []
    restrictions: list = []


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    name: str
    department: str
    description: str | None
    manager_id: int | None
    manager_name: str | None = None
    status: AgentStatus
    mode: AgentMode
    responsibilities: list | None
    restrictions: list | None
    created_at: datetime
    updated_at: datetime
    version: int


class EmployeeListResponse(BaseModel):
    items: list[EmployeeRead]
    total: int


class AgentTimelineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    event_type: AgentEventType
    description: str | None
    data: dict | None
    timestamp: datetime


class KpiDefinitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    name: str
    description: str | None
