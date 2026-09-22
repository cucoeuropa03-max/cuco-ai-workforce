"""WeKnora integration package.

Public surface:
- :class:`WeKnoraClient` — the transport-agnostic interface.
- :func:`get_weknora_client` — selects Mock/API/MCP/Disabled from settings.
"""
from app.integrations.weknora.base_client import DisabledWeKnoraClient, WeKnoraClient
from app.integrations.weknora.factory import get_weknora_client

__all__ = ["WeKnoraClient", "DisabledWeKnoraClient", "get_weknora_client"]
