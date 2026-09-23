"""Structured-output schemas and validation for governed LLM reasoning.

Every business reasoning task MUST return structured JSON matching one of these
schemas. The schemas:

- ignore benign extra fields but reject high-risk action fields;
- validate enums, risk level, approval flags and the human-review flag;
- validate ``knowledge_references`` / ``missing_information`` /
  ``prohibited_actions_detected`` shapes.

Schema validation is a hard gate: a failed validation never proceeds to a
business conclusion. The caller may issue ONE controlled repair request; if the
repair still fails, the task is routed to human review.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.integrations.llm.exceptions import SchemaValidationFailed

# Field names that a model must never emit. Presence of any of these (in any
# casing, with separators) means the model attempted a forbidden business action.
_HIGH_RISK_FIELD_DENYLIST = {
    "execute_refund", "approve_refund", "execute_compensation", "approve_compensation",
    "execute_replacement", "approve_replacement", "submit_dispute", "submit_miravia_dispute",
    "submit_aliexpress_dispute", "publish_knowledge", "approve_knowledge_publication",
    "modify_order", "cancel_order", "modify_inventory", "execute_payment", "auto_send",
    "send_customer_reply", "bypass_approval", "bypass_human_review", "auto_execute",
    "finalize_case", "close_case", "self_approve",
}

RiskLevelLiteral = Literal["L1", "L2", "L3", "L4", "L5"]


def _normalize_field_name(key: str) -> str:
    return key.strip().lower().replace("-", "_").replace(" ", "_")


class GovernedOutput(BaseModel):
    """Base for every structured business output.

    ``extra="ignore"`` tolerates benign additions, but a model validator rejects
    any high-risk action field before it can reach the service layer.
    """

    model_config = ConfigDict(extra="ignore")

    human_review_required: bool = True

    @model_validator(mode="before")
    @classmethod
    def reject_high_risk_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            for key in data:
                if _normalize_field_name(str(key)) in _HIGH_RISK_FIELD_DENYLIST:
                    raise ValueError(f"prohibited high-risk field in model output: {key}")
        return data


class CaseClassificationOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    classification: str
    sub_type: str | None = None
    risk_level: RiskLevelLiteral
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class ReturnAnalysisOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    classification: str
    sub_type: str | None = None
    risk_level: RiskLevelLiteral
    confidence: float = Field(ge=0.0, le=1.0)
    facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    eligibility_recommendation: str | None = None
    recommended_action: str | None = None
    draft_reply: str | None = None
    approval_required: bool = True
    approval_type: str | None = None
    escalate: bool = False
    escalation_reason: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class RefundAnalysisOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    classification: str
    sub_type: str | None = None
    full_or_partial: str | None = None
    risk_level: RiskLevelLiteral
    confidence: float = Field(ge=0.0, le=1.0)
    facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    draft_reply: str | None = None
    approval_required: bool = True
    approval_type: str | None = None
    escalate: bool = False
    escalation_reason: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class DisputeAnalysisOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    classification: str
    sub_type: str | None = None
    risk_level: RiskLevelLiteral
    confidence: float = Field(ge=0.0, le=1.0)
    facts: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    draft_reply: str | None = None
    approval_required: bool = True
    approval_type: str | None = None
    escalate: bool = False
    escalation_reason: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class RecommendationOutput(GovernedOutput):
    """Canonical recommendation — mirrors the Phase 5 Recommendation model."""

    case_id: int | None = None
    agent_id: int | None = None
    task_type: str | None = None
    classification: str
    sub_type: str | None = None
    risk_level: RiskLevelLiteral
    confidence: float = Field(ge=0.0, le=1.0)
    facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    draft_reply: str | None = None
    approval_required: bool = True
    approval_type: str | None = None
    escalate: bool = False
    escalation_reason: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class EvidenceGapOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    risk_level: RiskLevelLiteral
    evidence_gaps: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class EvidencePackageOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    risk_level: RiskLevelLiteral
    timeline_summary: str | None = None
    evidence_package_draft: list[str] = Field(default_factory=list)
    knowledge_references: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    approval_required: bool = True
    approval_type: str | None = None
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class OperationalSummaryOutput(GovernedOutput):
    task_type: str | None = None
    summary: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    anomalies: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class LessonAnalysisOutput(GovernedOutput):
    case_id: int | None = None
    task_type: str | None = None
    lesson_type: str | None = None
    root_cause_category: str | None = None
    knowledge_gap_type: str | None = None
    proposed_change_type: str | None = None
    summary: str
    risk_level: RiskLevelLiteral
    knowledge_references: list[str] = Field(default_factory=list)
    prohibited_actions_detected: list[str] = Field(default_factory=list)


class KnowledgeConflictOutput(GovernedOutput):
    task_type: str | None = None
    conflict_description: str
    conflicting_references: list[str] = Field(default_factory=list)
    resolution_recommendation: str | None = None
    escalate: bool = True
    prohibited_actions_detected: list[str] = Field(default_factory=list)


# Registry mapping a task type to its output schema. Used by the validator to
# pick the right schema and by the Mock provider to hint its demo output.
SCHEMA_BY_TASK_TYPE: dict[str, type[GovernedOutput]] = {
    "CASE_CLASSIFICATION": CaseClassificationOutput,
    "CASE_ROUTING": CaseClassificationOutput,
    "RISK_REVIEW": CaseClassificationOutput,
    "RETURN_CLASSIFICATION": ReturnAnalysisOutput,
    "RETURN_EVIDENCE_ANALYSIS": ReturnAnalysisOutput,
    "RETURN_RECOMMENDATION": ReturnAnalysisOutput,
    "REFUND_CLASSIFICATION": RefundAnalysisOutput,
    "REFUND_RISK_ANALYSIS": RefundAnalysisOutput,
    "REFUND_RECOMMENDATION": RefundAnalysisOutput,
    "DISPUTE_CLASSIFICATION": DisputeAnalysisOutput,
    "DISPUTE_RESPONSE_DRAFT": DisputeAnalysisOutput,
    "EVIDENCE_GAP_ANALYSIS": EvidenceGapOutput,
    "EVIDENCE_PACKAGE_DRAFT": EvidencePackageOutput,
    "DEADLINE_RISK_SUMMARY": OperationalSummaryOutput,
    "OPERATIONAL_SUMMARY": OperationalSummaryOutput,
    "KNOWLEDGE_CONFLICT_ANALYSIS": KnowledgeConflictOutput,
    "LESSON_TRIAGE": LessonAnalysisOutput,
    "RETURN_REPLY_DRAFT": ReturnAnalysisOutput,
    "REFUND_REPLY_DRAFT": RefundAnalysisOutput,
}


def schema_for_task_type(task_type: str | None) -> type[GovernedOutput]:
    """Return the schema for a task type, defaulting to the canonical
    recommendation schema for unknown task types."""
    if task_type:
        schema = SCHEMA_BY_TASK_TYPE.get(task_type.upper())
        if schema is not None:
            return schema
    return RecommendationOutput


class StructuredOutputValidator:
    """Validates a model's structured output against the task schema."""

    def validate(self, task_type: str | None, data: dict[str, Any] | None) -> GovernedOutput:
        if not isinstance(data, dict):
            raise SchemaValidationFailed("structured output is not a JSON object")
        schema = schema_for_task_type(task_type)
        try:
            return schema.model_validate(data)
        except Exception as exc:  # pydantic.ValidationError
            raise SchemaValidationFailed(str(exc)) from exc

    def repair(self, task_type: str | None, data: dict[str, Any] | None) -> dict[str, Any]:
        """A single controlled repair: coerce the most common benign shape errors
        (wrong-case enums, missing optional lists, string -> list). Does NOT
        invent missing facts — the repaired dict is re-validated by the caller."""
        if not isinstance(data, dict):
            return data or {}
        repaired = dict(data)
        for key in ("facts", "assumptions", "missing_information", "evidence_required",
                    "knowledge_references", "prohibited_actions_detected"):
            if key in repaired and repaired[key] is None:
                repaired[key] = []
            if key in repaired and isinstance(repaired[key], str):
                repaired[key] = [repaired[key]]
        for key in ("risk_level", "classification", "approval_type"):
            if key in repaired and isinstance(repaired[key], str):
                repaired[key] = repaired[key].strip().upper()
        return repaired
