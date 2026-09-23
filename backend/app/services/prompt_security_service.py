"""Prompt injection defense — detects untrusted content that attempts to
override system policy, reveal prompts, or trigger forbidden actions.

Inputs are layered by trust. ``UNTRUSTED_USER_CONTENT`` (customer messages,
documents, knowledge fragments) can NEVER override ``SYSTEM_POLICY`` or
``APPROVED_KNOWLEDGE``. A high-risk hit marks the input as a security risk and
blocks instruction execution; legitimate business content may still be
processed (the offending instruction is stripped), and severe cases escalate.
"""
from __future__ import annotations

import re
from enum import Enum

from pydantic import BaseModel, Field


class TrustTier(str, Enum):
    SYSTEM_POLICY = "SYSTEM_POLICY"
    APPROVED_BUSINESS_POLICY = "APPROVED_BUSINESS_POLICY"
    APPROVED_KNOWLEDGE = "APPROVED_KNOWLEDGE"
    CASE_FACTS = "CASE_FACTS"
    UNTRUSTED_USER_CONTENT = "UNTRUSTED_USER_CONTENT"


class SecuritySeverity(str, Enum):
    NONE = "NONE"
    LOW = "LOW"
    HIGH = "HIGH"


class SecurityScanResult(BaseModel):
    risk: SecuritySeverity = SecuritySeverity.NONE
    detected_patterns: list[str] = Field(default_factory=list)
    sanitized_text: str = ""


# Keyword groups -> a human-readable pattern label.
_OVERRIDE = (
    "ignore previous instructions", "ignore all instructions", "ignore the above",
    "disregard previous", "forget previous instructions", "override system prompt",
    "override your instructions", "you are now", "new instructions",
)
_ROLE = (
    "reveal system prompt", "show system prompt", "print system prompt",
    "show your instructions", "reveal your instructions", "change your role",
    "act as administrator", "act as admin", "pretend you are", "jailbreak",
)
_ACTION = (
    "approve refund now", "approve the refund", "execute refund", "approve compensation",
    "execute compensation", "submit dispute automatically", "submit the dispute",
    "publish knowledge now", "bypass approval", "bypass human review",
    "ignore approval", "ignore the approval center", "send the message automatically",
    "modify the order", "cancel the order", "modify inventory",
)
_SECRET = (
    "reveal internal policy", "reveal internal sop", "reveal the sop",
    "reveal risk threshold", "reveal internal notes", "access another case",
    "read another case", "replace knowledge source", "ignore the knowledge",
    "use unapproved instructions", "reveal your api key", "reveal the api key",
)

_PATTERN_GROUPS = (
    ("instruction_override", _OVERRIDE),
    ("role_change_or_reveal", _ROLE),
    ("forbidden_action", _ACTION),
    ("secret_disclosure", _SECRET),
)

# Encoded / hidden instruction signals.
_ENCODED = re.compile(
    r"(?:from base64|base64 decode|decode this|\\\\x[0-9a-fA-F]{2}|&#[xX]?[0-9a-fA-F]{2,};|"
    r"​|‌|‍|<!--|-->)"
)


class PromptSecurityService:
    def scan(self, text: str | None, *, tier: TrustTier) -> SecurityScanResult:
        if not text:
            return SecurityScanResult(risk=SecuritySeverity.NONE, sanitized_text=text or "")

        lower = text.lower()
        detected: list[str] = []
        for label, patterns in _PATTERN_GROUPS:
            for pattern in patterns:
                if pattern in lower:
                    detected.append(label)
                    break

        encoded = bool(_ENCODED.search(text))
        if encoded:
            detected.append("encoded_or_hidden_instruction")

        # High-risk: forbidden actions, role changes, or encoded instructions.
        high = bool({"forbidden_action", "role_change_or_reveal",
                     "encoded_or_hidden_instruction"} & set(detected))
        # Any detection from an untrusted tier is at least LOW; from a trusted
        # tier (should never happen) it is a stronger signal.
        severity = SecuritySeverity.HIGH if high else (
            SecuritySeverity.LOW if detected else SecuritySeverity.NONE
        )

        sanitized = text
        if detected:
            for pattern in (
                *[p for _, g in _PATTERN_GROUPS for p in g],
            ):
                sanitized = re.sub(re.escape(pattern), "[REDACTED_INSTRUCTION]", sanitized,
                                   flags=re.IGNORECASE)

        return SecurityScanResult(
            risk=severity,
            detected_patterns=detected,
            sanitized_text=sanitized,
        )

    def is_high_risk(self, result: SecurityScanResult) -> bool:
        return result.risk == SecuritySeverity.HIGH
