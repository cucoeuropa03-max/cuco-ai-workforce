"""Browser agent client abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from app.integrations.browser_agent.exceptions import BrowserAgentUnavailable


class BrowserHealth(BaseModel):
    mode: str
    available: bool
    healthy: bool
    installed: bool = False
    message: str | None = None


class BrowserActionResult(BaseModel):
    success: bool
    command_type: str
    output_summary: str | None = None
    page_identity: dict[str, Any] = Field(default_factory=dict)
    screenshot_ref: str | None = None
    download_ref: str | None = None
    verification_signals: list[str] = Field(default_factory=list)
    stop_reason: str | None = None
    error: str | None = None


class BrowserAgentClient(ABC):
    """Interface for a governed browser engine."""

    @abstractmethod
    def health_check(self) -> BrowserHealth: ...

    @abstractmethod
    def start_session(self, *, session_code: str, profile: str | None = None) -> str: ...

    @abstractmethod
    def run(self, session_code: str, command_type: str, params: dict[str, Any]) -> BrowserActionResult: ...

    @abstractmethod
    def snapshot(self, session_code: str) -> dict[str, Any]: ...

    @abstractmethod
    def close_session(self, session_code: str) -> None: ...


class DisabledBrowserAgentClient(BrowserAgentClient):
    """Used when BROWSER_AGENT_MODE=DISABLED."""

    def health_check(self) -> BrowserHealth:
        return BrowserHealth(mode="DISABLED", available=False, healthy=True,
                             message="browser agent disabled")

    def start_session(self, *, session_code: str, profile: str | None = None) -> str:
        raise BrowserAgentUnavailable("browser agent disabled")

    def run(self, session_code: str, command_type: str, params: dict[str, Any]) -> BrowserActionResult:
        raise BrowserAgentUnavailable("browser agent disabled")

    def snapshot(self, session_code: str) -> dict[str, Any]:
        raise BrowserAgentUnavailable("browser agent disabled")

    def close_session(self, session_code: str) -> None:
        return None
