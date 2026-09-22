"""Factory that selects the right WeKnora client from configuration.

The mode comes only from environment configuration — never from a request —
so callers cannot override the base URL or switch transports.
"""
from app.core.config import settings
from app.integrations.weknora.api_client import APIWeKnoraClient
from app.integrations.weknora.base_client import DisabledWeKnoraClient, WeKnoraClient
from app.integrations.weknora.exceptions import WeKnoraConfigurationError
from app.integrations.weknora.mock_client import MockWeKnoraClient
from app.integrations.weknora.mcp_client import MCPWeKnoraClient
from app.models.enums import WeKnoraMode


def get_weknora_client() -> WeKnoraClient:
    """Return the WeKnora client for the configured mode."""
    mode = WeKnoraMode(settings.WEKNORA_MODE.strip().upper())

    if mode == WeKnoraMode.DISABLED:
        return DisabledWeKnoraClient()

    if mode == WeKnoraMode.MOCK:
        return MockWeKnoraClient()

    if mode in (WeKnoraMode.LOCAL, WeKnoraMode.REMOTE):
        if not settings.WEKNORA_BASE_URL:
            raise WeKnoraConfigurationError(
                "WEKNORA_BASE_URL is required for LOCAL/REMOTE mode"
            )
        if settings.WEKNORA_ENABLE_MCP:
            return MCPWeKnoraClient(
                base_url=settings.WEKNORA_BASE_URL,
                api_key=settings.WEKNORA_API_KEY,
                workspace_id=settings.WEKNORA_WORKSPACE_ID,
                timeout_seconds=settings.WEKNORA_TIMEOUT_SECONDS,
                max_retries=settings.WEKNORA_MAX_RETRIES,
                verify_ssl=settings.WEKNORA_VERIFY_SSL,
            )
        return APIWeKnoraClient(
            base_url=settings.WEKNORA_BASE_URL,
            api_key=settings.WEKNORA_API_KEY,
            workspace_id=settings.WEKNORA_WORKSPACE_ID,
            timeout_seconds=settings.WEKNORA_TIMEOUT_SECONDS,
            max_retries=settings.WEKNORA_MAX_RETRIES,
            verify_ssl=settings.WEKNORA_VERIFY_SSL,
        )

    raise WeKnoraConfigurationError(f"Unknown WEKNORA_MODE: {settings.WEKNORA_MODE}")
