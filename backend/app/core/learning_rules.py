"""Phase 6 learning rules — loads learning_rules.yaml, lesson_taxonomy.yaml and
lesson_review_rules.yaml from knowledge/config (never hardcoded in code)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

_KNOWLEDGE_CONFIG_DIR = Path(__file__).resolve().parents[3] / "knowledge" / "config"


@lru_cache(maxsize=1)
def _load(filename: str) -> dict:
    with open(_KNOWLEDGE_CONFIG_DIR / filename, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class LearningRules:
    """Read-only access to the learning rule files."""

    # ---- learning_rules.yaml ---------------------------------------------
    def lesson_creation(self) -> dict:
        return _load("learning_rules.yaml").get("lesson_creation", {})

    def create_on_actions(self) -> list[str]:
        return self.lesson_creation().get("create_on_actions", [])

    def require_human_feedback(self) -> bool:
        return bool(self.lesson_creation().get("require_human_feedback", True))

    def dedup_enabled(self) -> bool:
        return bool(_load("learning_rules.yaml").get("deduplication", {}).get("enabled", True))

    def auto_merge_max_risk(self) -> str:
        return _load("learning_rules.yaml").get("deduplication", {}).get("auto_merge_max_risk", "L3")

    def human_merge_risks(self) -> list[str]:
        return _load("learning_rules.yaml").get("deduplication", {}).get("human_merge_required", ["L4", "L5"])

    def publication(self) -> dict:
        return _load("learning_rules.yaml").get("publication", {})

    def privacy(self) -> dict:
        return _load("learning_rules.yaml").get("privacy", {})

    # ---- lesson_taxonomy.yaml --------------------------------------------
    def agent_scope(self, agent_code: str) -> dict | None:
        return _load("lesson_taxonomy.yaml").get("agent_learning_scope", {}).get(agent_code)

    def problem_hints(self) -> dict:
        return _load("lesson_taxonomy.yaml").get("problem_hints", {})

    def problem_hint(self, problem_type: str) -> dict:
        return self.problem_hints().get(problem_type, {})

    # ---- lesson_review_rules.yaml ----------------------------------------
    def review_rules(self) -> dict:
        return _load("lesson_review_rules.yaml")

    def high_risk_human_review(self) -> list[str]:
        return _load("lesson_review_rules.yaml").get("reviewer_requirements", {}).get("high_risk_human_review", ["L4", "L5"])

    def proposal_conditions(self) -> dict:
        return _load("lesson_review_rules.yaml").get("knowledge_proposal_conditions", {})
