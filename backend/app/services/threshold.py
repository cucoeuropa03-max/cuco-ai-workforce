"""Threshold Engine — monetary value tiers loaded from JSON (never hardcoded)."""
import json
from pathlib import Path

_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "approval_thresholds.json"


class ThresholdEngine:
    def __init__(self, thresholds: dict | None = None, config_path: Path = _CONFIG_PATH) -> None:
        if thresholds is None:
            with open(config_path, "r", encoding="utf-8") as fh:
                thresholds = json.load(fh)
        self._thresholds = thresholds

    def value_tier(self, amount: float) -> str:
        """Return the value tier for an amount: low / medium / high / critical."""
        if amount >= self._thresholds.get("critical_value", 300):
            return "critical"
        if amount >= self._thresholds.get("high_value", 100):
            return "high"
        if amount >= self._thresholds.get("medium_value", 50):
            return "medium"
        return "low"

    def thresholds(self) -> dict:
        return dict(self._thresholds)
