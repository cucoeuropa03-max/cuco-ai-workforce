"""Knowledge sync — a thin status view of the WeKnora connection.

No background sync runs in this phase. This service reports the configured mode,
workspace configuration state and (for the UI) which collections are mapped to
external knowledge bases vs. still ``REQUIRES_CONFIGURATION``.
"""
from __future__ import annotations

from app.core.config import settings
from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.health import HealthStatus
from app.services.knowledge_access_service import KnowledgeAccessService


class KnowledgeSyncService:
    def __init__(
        self,
        client: WeKnoraClient,
        access_service: KnowledgeAccessService | None = None,
    ) -> None:
        self._client = client
        self._access = access_service or KnowledgeAccessService()

    def status(self) -> HealthStatus:
        return self._client.health_check()

    def mode(self) -> str:
        return settings.WEKNORA_MODE.strip().upper()

    def mapping_status(self) -> dict:
        """Summarize which collections are still waiting for external ids."""
        total = 0
        configured = 0
        for col in self._access.collections():
            total += 1
            external = (
                col.get("external_workspace_id"),
                col.get("external_knowledge_base_id"),
            )
            if all(v and v != "REQUIRES_CONFIGURATION" for v in external):
                configured += 1
        return {
            "mode": self.mode(),
            "total_collections": total,
            "configured_collections": configured,
            "pending_configuration": total - configured,
        }
