"""Workflow configuration — loads the Phase 5 YAML rules (never hardcoded).

The four files live in ``backend/app/config/`` and are cached on first read:
workflow_rules.yaml, workflow_states.yaml, sla_rules.yaml, evidence_templates.yaml.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

_CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@lru_cache(maxsize=1)
def _load(filename: str) -> dict:
    with open(_CONFIG_DIR / filename, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class WorkflowConfigService:
    """Read-only access to the workflow rule files."""

    def routing(self) -> dict:
        return _load("workflow_rules.yaml").get("routing", {})

    def route(self, case_type: str) -> str:
        routing = self.routing()
        return routing.get(case_type, routing.get("UNKNOWN", "AGT-COO"))

    def escalation_risk_levels(self) -> list[str]:
        return _load("workflow_rules.yaml").get("escalation", {}).get("risk_levels", [])

    def escalation_on_conflict(self) -> bool:
        return bool(
            _load("workflow_rules.yaml").get("escalation", {}).get("knowledge_conflict", False)
        )

    def states(self) -> dict[str, list[str]]:
        return _load("workflow_states.yaml").get("states", {})

    def allowed_transitions(self, state: str) -> list[str]:
        return self.states().get(state, [])

    def sla_hours(self, case_type: str) -> int:
        sla = _load("sla_rules.yaml").get("sla", {})
        entry = sla.get(case_type, sla.get("DEFAULT", {}))
        return int(entry.get("hours", 48))

    def alert_ratios(self) -> dict:
        return _load("sla_rules.yaml").get(
            "alerts", {"yellow_ratio": 0.5, "red_ratio": 0.8, "critical_ratio": 1.0}
        )

    def evidence_template(self, case_type: str) -> list[str]:
        return _load("evidence_templates.yaml").get("templates", {}).get(case_type, [])
