"""Knowledge access — scope resolution and the knowledge scope matrix.

The scope matrix lives in ``knowledge/config/weknora_collections.yaml``. This
service is the ONLY place that decides which logical scopes an agent may search,
based on the agent's code and the case's type/platform. Requests can narrow the
scope but can never widen it.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

# services/ -> app/ -> backend/ -> project root
_COLLECTIONS_PATH = (
    Path(__file__).resolve().parents[3] / "knowledge" / "config" / "weknora_collections.yaml"
)


@lru_cache(maxsize=1)
def _load_collections() -> tuple[dict, ...]:
    with open(_COLLECTIONS_PATH, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return tuple(data.get("collections", []))


class KnowledgeAccessService:
    """Resolves and enforces the agent → scope access matrix."""

    def collections(self) -> list[dict]:
        return list(_load_collections())

    def collection(self, scope_code: str) -> dict | None:
        for col in _load_collections():
            if col.get("local_scope_code") == scope_code:
                return col
        return None

    def scope_codes(self) -> list[str]:
        return [c["local_scope_code"] for c in _load_collections()]

    def resolve_applied_scopes(
        self,
        *,
        agent_code: str | None,
        case_type: str | None,
        platform: str | None,
        requested_scopes: list[str] | None = None,
    ) -> list[str]:
        """Return the scopes an agent may actually search for the given case.

        The result is the intersection of (agent-allowed) ∩ (case-type/platform
        allowed) ∩ (requested). A request can only ever narrow the result.
        """
        applied: list[str] = []
        for col in _load_collections():
            allowed_agents = col.get("allowed_agents") or []
            if agent_code and agent_code not in allowed_agents:
                continue
            if not col.get("searchable", True):
                continue

            allowed_case_types = col.get("allowed_case_types") or []
            if case_type and allowed_case_types and case_type not in allowed_case_types:
                continue

            if platform:
                allowed_platforms = col.get("allowed_platforms") or []
                if allowed_platforms and platform not in allowed_platforms:
                    continue

            applied.append(col["local_scope_code"])

        if requested_scopes:
            requested_set = set(requested_scopes)
            applied = [s for s in applied if s in requested_set]

        return applied

    def writable_scopes(self) -> set[str]:
        return {
            col["local_scope_code"] for col in _load_collections() if col.get("writable")
        }

    def scope_permissions_for_agent(self, agent_code: str) -> list[dict]:
        """Return the permission view (scope_code + booleans) for an agent."""
        result: list[dict] = []
        for col in _load_collections():
            allowed_agents = col.get("allowed_agents") or []
            is_allowed = agent_code in allowed_agents
            result.append(
                {
                    "scope_code": col["local_scope_code"],
                    "display_name": col.get("display_name"),
                    "can_search": is_allowed and bool(col.get("searchable", True)),
                    "can_view_source": is_allowed,
                    "can_propose_change": is_allowed,
                    "can_publish": False,  # no agent may publish; human-only
                }
            )
        return result
