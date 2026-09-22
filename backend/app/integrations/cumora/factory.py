"""Selects the right Cumora client from configuration."""
from __future__ import annotations

from app.core.config import settings
from app.integrations.cumora.api_client import APICumoraClient
from app.integrations.cumora.base_client import CumoraClient, DisabledCumoraClient
from app.integrations.cumora.exceptions import CumoraConfigurationError
from app.integrations.cumora.mock_client import MockCumoraClient
from app.models.enums import CumoraMode


def get_cumora_client() -> CumoraClient:
    mode = CumoraMode(settings.CUMORA_MODE.strip().upper())
    if mode == CumoraMode.DISABLED:
        return DisabledCumoraClient()
    if mode == CumoraMode.MOCK:
        return MockCumoraClient()
    if mode in (CumoraMode.LOCAL, CumoraMode.REMOTE):
        if not settings.CUMORA_BASE_URL:
            raise CumoraConfigurationError("CUMORA_BASE_URL is required for LOCAL/REMOTE")
        return APICumoraClient(
            base_url=settings.CUMORA_BASE_URL,
            api_key=settings.CUMORA_API_KEY,
            timeout_seconds=settings.CUMORA_TIMEOUT_SECONDS,
            max_retries=settings.CUMORA_MAX_RETRIES,
            verify_ssl=settings.CUMORA_VERIFY_SSL,
        )
    raise CumoraConfigurationError(f"Unknown CUMORA_MODE: {settings.CUMORA_MODE}")
