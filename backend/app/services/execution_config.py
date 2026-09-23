"""Execution governance configuration loader (Phase 10).

All action, risk, policy, browser and verification rules are loaded from YAML —
never hardcoded in business logic.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

_CONFIG_DIR = Path(__file__).resolve().parents[3] / "knowledge" / "config"


@lru_cache(maxsize=1)
def _load(name: str) -> dict:
    with open(_CONFIG_DIR / name, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def actions_config() -> list[dict]:
    return _load("execution_actions.yaml").get("actions", [])


def policies_config() -> dict:
    return _load("execution_policies.yaml")


def browser_governance_config() -> dict:
    return _load("browser_governance.yaml")


def risk_rules_config() -> dict:
    return _load("execution_risk_rules.yaml")


def verification_rules_config() -> dict:
    return _load("execution_verification_rules.yaml")


def allowed_domains_config() -> dict:
    return _load("browser_allowed_domains.yaml")


def download_rules_config() -> dict:
    return _load("browser_download_rules.yaml")


def session_rules_config() -> dict:
    return _load("browser_session_rules.yaml")


def default_maturity_level() -> str:
    return policies_config().get("default_maturity_level", "LEVEL_1_OBSERVE")


def agent_maturity(agent_code: str) -> str:
    mapping = policies_config().get("agent_maturity", {})
    return mapping.get(agent_code, default_maturity_level())


def allowed_domains() -> list[str]:
    return allowed_domains_config().get("allowed_domains", [])


def token_ttl_seconds() -> int:
    return int(policies_config().get("token_ttl_seconds", 300))


def risk_order() -> list[str]:
    return risk_rules_config().get("risk_order", ["L1", "L2", "L3", "L4", "L5"])
