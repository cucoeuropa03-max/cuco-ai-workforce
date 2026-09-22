"""Assignment Engine — maps a case type to the responsible agent.

Rules are configurable via ``app/config/assignment_rules.json`` so future
case types can be added without code changes.
"""
import json
from pathlib import Path

from app.models.enums import CaseType

_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "assignment_rules.json"
_FALLBACK = "AGT-COO"


class AssignmentEngine:
    def __init__(self, rules: dict | None = None, config_path: Path = _CONFIG_PATH) -> None:
        if rules is None:
            with open(config_path, "r", encoding="utf-8") as fh:
                rules = json.load(fh)
        self._rules = rules

    def resolve(self, case_type: CaseType | str) -> str:
        """Return the employee_code responsible for the given case type."""
        key = case_type.value if isinstance(case_type, CaseType) else str(case_type)
        return self._rules.get(key, self._rules.get("UNKNOWN", _FALLBACK))

    def rules(self) -> dict:
        return dict(self._rules)
