"""Data minimization — rule-based anonymization of customer data before a lesson
or knowledge proposal is created.

No NER/LLM is used; this redacts deterministic sensitive patterns (email, phone,
card, credentials, verification codes). If a sensitive pattern cannot be
redacted, the caller must block the knowledge proposal.
"""
from __future__ import annotations

import re
from enum import Enum
from typing import Any

from app.core.learning_rules import LearningRules

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"\+?\d[\d\s().\-]{6,}\d")
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_CREDENTIAL = re.compile(r"(?i)(api[_-]?key|apikey|token|password|secret|passwd)\s*[:=]\s*\S+")
_VERIFICATION = re.compile(r"(?i)\b(verification|otp|auth|security)\s*code\s*[:=]?\s*\S{3,}")
_ORDER_REF = re.compile(r"\b(?:order|pedido|ord)\s*(?:#|no\.?|number)?\s*[:=]?\s*[A-Za-z0-9-]{4,}\b", re.IGNORECASE)


class DataMinimizationService:
    def __init__(self, rules: LearningRules | None = None) -> None:
        self._rules = rules or LearningRules()
        self._privacy = self._rules.privacy()

    def anonymize(self, text: str | None) -> str:
        if not text:
            return text or ""
        value = _EMAIL.sub("[EMAIL]", text)
        value = _CREDENTIAL.sub("[CREDENTIAL]", value)
        value = _VERIFICATION.sub("[CODE]", value)
        value = _CARD.sub("[CARD]", value)
        value = _PHONE.sub("[PHONE]", value)
        if not self._privacy.get("retain_order_reference", False):
            value = _ORDER_REF.sub("[ORDER_REF]", value)
        return value

    def anonymize_structure(self, data: Any) -> Any:
        if isinstance(data, Enum):
            return data
        if isinstance(data, dict):
            return {k: self.anonymize_structure(v) for k, v in data.items()}
        if isinstance(data, list):
            return [self.anonymize_structure(v) for v in data]
        if isinstance(data, str):
            return self.anonymize(data)
        return data

    def contains_sensitive(self, text: str | None) -> bool:
        if not text:
            return False
        return bool(_EMAIL.search(text) or _CARD.search(text) or _CREDENTIAL.search(text))

    def minimize_lesson_fields(self, fields: dict) -> tuple[dict, bool]:
        """Return (minimized_fields, success). Success is False when a sensitive
        pattern remains after redaction (caller must block the proposal)."""
        minimized = self.anonymize_structure(fields)
        success = True
        for key in ("original_input_snapshot", "human_feedback", "correction_reason",
                    "human_final_output", "original_ai_output", "difference_summary"):
            value = minimized.get(key)
            if isinstance(value, str) and self.contains_sensitive(value):
                success = False
        return minimized, success
