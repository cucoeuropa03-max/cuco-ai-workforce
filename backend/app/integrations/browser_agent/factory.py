"""Builds the browser agent client from trusted configuration only."""
from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.integrations.browser_agent.agent_browser_client import AgentBrowserClient
from app.integrations.browser_agent.base_client import BrowserAgentClient, DisabledBrowserAgentClient
from app.integrations.browser_agent.exceptions import BrowserAgentConfigurationError
from app.integrations.browser_agent.mock_browser_client import MockBrowserAgentClient
from app.models.enums import BrowserAgentMode


def build_browser_client() -> BrowserAgentClient:
    mode = BrowserAgentMode(settings.BROWSER_AGENT_MODE.strip().upper())
    if mode == BrowserAgentMode.MOCK:
        return MockBrowserAgentClient()
    if mode == BrowserAgentMode.DISABLED:
        return DisabledBrowserAgentClient()
    if mode == BrowserAgentMode.LIVE:
        return AgentBrowserClient()
    raise BrowserAgentConfigurationError(f"unknown BROWSER_AGENT_MODE: {settings.BROWSER_AGENT_MODE}")


@lru_cache
def get_browser_client() -> BrowserAgentClient:
    return build_browser_client()
