"""Real agent-browser client — a thin, honest adapter.

The agent-browser CLI/skill is NOT installed in this environment (verified via
``agent-browser --version`` -> command not found). This client therefore reports
``available=False`` instead of fabricating commands or results. When
agent-browser is installed and its actual command set is confirmed, this adapter
can be completed against that version.
"""
from __future__ import annotations

import shutil
from typing import Any

from app.integrations.browser_agent.base_client import BrowserActionResult, BrowserAgentClient, BrowserHealth
from app.integrations.browser_agent.exceptions import BrowserAgentUnavailable


class AgentBrowserClient(BrowserAgentClient):
    def __init__(self) -> None:
        self._installed = shutil.which("agent-browser") is not None

    def health_check(self) -> BrowserHealth:
        return BrowserHealth(
            mode="LIVE",
            available=self._installed,
            healthy=self._installed,
            installed=self._installed,
            message=None if self._installed else "agent-browser is not installed",
        )

    def _require(self) -> None:
        if not self._installed:
            raise BrowserAgentUnavailable(
                "agent-browser is not installed; run `agent-browser --version` to verify"
            )

    def start_session(self, *, session_code: str, profile: str | None = None) -> str:
        self._require()
        raise BrowserAgentUnavailable("agent-browser adapter not yet wired to the installed version")

    def run(self, session_code: str, command_type: str, params: dict[str, Any]) -> BrowserActionResult:
        self._require()
        raise BrowserAgentUnavailable("agent-browser adapter not yet wired to the installed version")

    def snapshot(self, session_code: str) -> dict[str, Any]:
        self._require()
        raise BrowserAgentUnavailable("agent-browser adapter not yet wired to the installed version")

    def close_session(self, session_code: str) -> None:
        self._require()
        raise BrowserAgentUnavailable("agent-browser adapter not yet wired to the installed version")
