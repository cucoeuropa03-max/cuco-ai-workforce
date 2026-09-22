"""Cumora health status model."""
from __future__ import annotations

from pydantic import BaseModel


class HealthStatus(BaseModel):
    mode: str
    available: bool
    healthy: bool
    latency_ms: int | None = None
    message: str | None = None
    workspace_configured: bool = False
    write_enabled: bool = False
    agent_engine_enabled: bool = False
