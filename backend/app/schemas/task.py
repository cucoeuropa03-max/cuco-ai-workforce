"""Pydantic schemas for Task."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CasePriority, TaskStatus


class TaskCreate(BaseModel):
    case_id: int
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    status: TaskStatus = TaskStatus.OPEN
    priority: CasePriority = CasePriority.NORMAL
    owner: str | None = None
    assigned_to: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    status: TaskStatus | None = None
    priority: CasePriority | None = None
    owner: str | None = None
    assigned_to: str | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_number: str
    case_id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: CasePriority
    owner: str | None
    assigned_to: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    version: int


class TaskListResponse(BaseModel):
    items: list[TaskRead]
    total: int
