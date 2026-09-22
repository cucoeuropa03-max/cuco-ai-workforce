"""WeKnora health status model and summary helper."""
from pydantic import BaseModel


class HealthStatus(BaseModel):
    """A point-in-time view of WeKnora connectivity and configuration."""

    mode: str
    available: bool
    healthy: bool
    latency_ms: int | None = None
    message: str | None = None
    workspace_configured: bool = False
    write_enabled: bool = False


def summarize_health(status: HealthStatus) -> dict:
    """Return a JSON-safe dict suitable for the health endpoint / UI."""
    return status.model_dump()
