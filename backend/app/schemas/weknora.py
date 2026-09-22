"""Pydantic schemas for the WeKnora integration endpoints."""
from pydantic import BaseModel


class WeKnoraHealthResponse(BaseModel):
    mode: str
    available: bool
    healthy: bool
    latency_ms: int | None = None
    message: str | None = None
    workspace_configured: bool = False
    write_enabled: bool = False


class WeKnoraKnowledgeBaseRead(BaseModel):
    knowledge_base_id: str
    workspace_id: str | None
    name: str
    description: str | None
    document_count: int | None
    scope_code: str | None


class WeKnoraWorkspaceRead(BaseModel):
    workspace_id: str
    name: str
    description: str | None
