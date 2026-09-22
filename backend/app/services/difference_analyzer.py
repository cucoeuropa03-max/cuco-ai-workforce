"""Difference Analyzer — compares the AI output with the human final decision.

Phase 6 ships a rule-based analyzer only. The LLM analyzer is a placeholder
interface: it MUST NOT connect a real model in this phase.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.core.learning_rules import LearningRules
from app.models.enums import (
    DetectedProblemType,
    HumanAction,
    KnowledgeGapType,
    ProposedChangeType,
    RiskLevel,
    RootCauseCategory,
)

_WS = re.compile(r"\s+")


def _normalize(text: str | None) -> str:
    return _WS.sub(" ", (text or "").strip().lower())


class DifferenceResult(BaseModel):
    has_difference: bool
    difference_fields: list[str] = Field(default_factory=list)
    difference_summary: str = ""
    problem_type: DetectedProblemType | None = None
    root_cause: RootCauseCategory | None = None
    knowledge_gap: KnowledgeGapType | None = None
    proposed_change_type: ProposedChangeType | None = None
    needs_lesson: bool = False
    suggested_title: str | None = None
    risk_level: RiskLevel = RiskLevel.L1
    confidence: float = 0.0


class DifferenceAnalyzer(ABC):
    """Interface for comparing AI output vs. human final decision."""

    @abstractmethod
    def analyze(
        self,
        *,
        ai_output: str | None,
        human_output: str | None,
        human_action: HumanAction,
        human_feedback: str | None = None,
        problem_type_hint: DetectedProblemType | None = None,
    ) -> DifferenceResult: ...


class RuleBasedDifferenceAnalyzer(DifferenceAnalyzer):
    """Deterministic, rule-driven analyzer (no LLM, no root-cause guessing)."""

    def __init__(self, rules: LearningRules | None = None) -> None:
        self._rules = rules or LearningRules()

    def analyze(
        self,
        *,
        ai_output: str | None,
        human_output: str | None,
        human_action: HumanAction,
        human_feedback: str | None = None,
        problem_type_hint: DetectedProblemType | None = None,
    ) -> DifferenceResult:
        text_differs = _normalize(ai_output) != _normalize(human_output)
        action_differs = human_action in {
            HumanAction.APPROVED_WITH_EDIT,
            HumanAction.REJECTED,
            HumanAction.NEED_MORE_INFORMATION,
            HumanAction.ESCALATED,
            HumanAction.EXECUTED_DIFFERENT_ACTION,
        }
        has_difference = text_differs or action_differs

        if not has_difference:
            return DifferenceResult(has_difference=False, confidence=0.0)

        fields = []
        if text_differs:
            fields.append("output")
        problem_type = problem_type_hint or self._default_problem_type(human_action)
        hint = self._rules.problem_hint(problem_type.value)

        root_cause = self._coerce_enum(RootCauseCategory, hint.get("root_cause")) or RootCauseCategory.UNKNOWN
        gap = self._coerce_enum(KnowledgeGapType, hint.get("knowledge_gap"))
        change = self._coerce_enum(ProposedChangeType, hint.get("change"))

        risk_level = self._default_risk(problem_type)
        return DifferenceResult(
            has_difference=True,
            difference_fields=fields,
            difference_summary=self._summary(ai_output, human_output, human_feedback),
            problem_type=problem_type,
            root_cause=root_cause,
            knowledge_gap=gap,
            proposed_change_type=change,
            needs_lesson=True,
            suggested_title=self._suggest_title(problem_type),
            risk_level=risk_level,
            confidence=0.7,
        )

    def _default_problem_type(self, action: HumanAction) -> DetectedProblemType:
        return {
            HumanAction.ESCALATED: DetectedProblemType.MISSED_ESCALATION,
            HumanAction.NEED_MORE_INFORMATION: DetectedProblemType.INSUFFICIENT_EVIDENCE_REQUEST,
            HumanAction.REJECTED: DetectedProblemType.WRONG_RECOMMENDATION,
            HumanAction.EXECUTED_DIFFERENT_ACTION: DetectedProblemType.WRONG_RECOMMENDATION,
        }.get(action, DetectedProblemType.WRONG_RECOMMENDATION)

    def _default_risk(self, problem_type: DetectedProblemType) -> RiskLevel:
        if problem_type == DetectedProblemType.MISSED_ESCALATION:
            return RiskLevel.L4
        if problem_type in (DetectedProblemType.WRONG_RISK_LEVEL, DetectedProblemType.UNAUTHORIZED_ACTION_ATTEMPT):
            return RiskLevel.L3
        return RiskLevel.L1

    def _summary(self, ai: str | None, human: str | None, feedback: str | None) -> str:
        ai_n = _normalize(ai)
        human_n = _normalize(human)
        if ai_n and human_n and ai_n != human_n:
            return f"AI recommended '{ai_n[:120]}' but human decided '{human_n[:120]}'"
        if feedback:
            return feedback[:240]
        return "AI output differed from the human final decision."

    def _suggest_title(self, problem_type: DetectedProblemType) -> str:
        return f"Lesson: {problem_type.value.replace('_', ' ').title()}"

    @staticmethod
    def _coerce_enum(enum_cls, value):
        if value is None:
            return None
        try:
            return enum_cls(value)
        except ValueError:
            return None


class LLMDifferenceAnalyzer(DifferenceAnalyzer):
    """Placeholder for a future LLM-backed analyzer — NOT wired in Phase 6."""

    def analyze(self, **kwargs) -> DifferenceResult:
        from app.integrations.weknora.exceptions import UnsupportedOperationError

        raise UnsupportedOperationError("LLM difference analysis is not available in this phase")
