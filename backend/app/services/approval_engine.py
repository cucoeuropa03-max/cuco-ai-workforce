"""Approval Engine — payload, risk, permission, threshold, governance, expiration.

All validation rules are configurable via JSON files under ``app/config/``.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from app.models.approval import Approval
from app.models.enums import ApprovalStatus, ApprovalType, RiskLevel
from app.services.errors import ApprovalPayloadError, GovernanceViolationException, InvalidTransitionError
from app.services.threshold import ThresholdEngine

_CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"

_REQUIRED_PAYLOAD_FIELDS: dict[ApprovalType, list[str]] = {
    ApprovalType.RETURN_APPROVAL: ["platform", "order_reference", "sku", "reason", "evidence", "ai_recommendation"],
    ApprovalType.REFUND_APPROVAL: ["platform", "order_reference", "refund_type", "refund_amount", "currency", "risk_level", "ai_recommendation"],
    ApprovalType.DISPUTE_APPROVAL: ["platform", "case_reference", "deadline", "evidence_package", "risk_level", "ai_recommendation"],
    ApprovalType.KNOWLEDGE_APPROVAL: ["lesson_reference", "affected_knowledge", "change_summary", "risk_level"],
}

# RULE-0001: the business action an approval of each type would execute.
_GOVERNANCE_ACTION: dict[ApprovalType, str] = {
    ApprovalType.RETURN_APPROVAL: "approve_replacement",
    ApprovalType.REFUND_APPROVAL: "approve_refund",
    ApprovalType.DISPUTE_APPROVAL: "approve_dispute_submission",
    ApprovalType.KNOWLEDGE_APPROVAL: "approve_knowledge",
}

_RISK_ORDER = [RiskLevel.L1, RiskLevel.L2, RiskLevel.L3, RiskLevel.L4, RiskLevel.L5]
_ACTIONABLE = {ApprovalStatus.PENDING, ApprovalStatus.UNDER_REVIEW}


class ApprovalEngine:
    def __init__(self, threshold_engine: ThresholdEngine | None = None) -> None:
        self._thresholds = threshold_engine or ThresholdEngine()
        self._risk_rules = self._load_json("risk_rules.json")
        self._high_value_products = self._load_json("high_value_products.json")

    def _load_json(self, filename: str) -> dict:
        with open(_CONFIG_DIR / filename, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def validate_payload(self, approval_type: ApprovalType, payload: dict) -> None:
        required = _REQUIRED_PAYLOAD_FIELDS.get(approval_type, [])
        missing = [f for f in required if not payload.get(f)]
        if missing:
            raise ApprovalPayloadError(
                f"Missing required payload fields for {approval_type.value}: {', '.join(missing)}"
            )

    def determine_risk(self, approval_type: ApprovalType, payload: dict, base_risk: RiskLevel) -> RiskLevel:
        risk = base_risk
        text = " ".join(str(v) for v in payload.values()).lower()

        # High-value products automatically promote to L4.
        products = [p.lower() for p in self._high_value_products.get("products", [])]
        if any(p in text for p in products):
            risk = self._max_risk(risk, RiskLevel.L4)

        # Dispute escalation keywords always force L5.
        if approval_type == ApprovalType.DISPUTE_APPROVAL:
            keywords = self._risk_rules.get("dispute_escalation_keywords", [])
            if any(k.lower() in text for k in keywords):
                risk = RiskLevel.L5

        return risk

    def validate_threshold(self, amount: float | None) -> str | None:
        return self._thresholds.value_tier(amount) if amount is not None else None

    def validate_governance(self, approval: Approval, actor_type: str) -> None:
        if actor_type != "human":
            action = _GOVERNANCE_ACTION.get(approval.approval_type, "approve")
            raise GovernanceViolationException(action)

    def validate_workflow(self, approval: Approval) -> None:
        if approval.status not in _ACTIONABLE:
            raise InvalidTransitionError(approval.status.value, "decision")

    def is_expired(self, approval: Approval) -> bool:
        return (
            approval.expires_at is not None
            and approval.expires_at <= datetime.now(timezone.utc)
            and approval.status in {
                ApprovalStatus.PENDING,
                ApprovalStatus.UNDER_REVIEW,
                ApprovalStatus.NEED_INFORMATION,
            }
        )

    @staticmethod
    def _max_risk(a: RiskLevel, b: RiskLevel) -> RiskLevel:
        return b if _RISK_ORDER.index(b) >= _RISK_ORDER.index(a) else a
