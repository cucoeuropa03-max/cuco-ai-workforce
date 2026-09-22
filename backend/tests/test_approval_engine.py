"""Unit tests for the Approval/Threshold/Governance engines."""
import pytest

from app.models.approval import Approval
from app.models.enums import ApprovalType, RiskLevel
from app.services.approval_engine import ApprovalEngine
from app.services.errors import ApprovalPayloadError, GovernanceViolationException
from app.services.threshold import ThresholdEngine


def test_threshold_engine_value_tier():
    engine = ThresholdEngine(
        thresholds={"low_value": 20, "medium_value": 50, "high_value": 100, "critical_value": 300}
    )
    assert engine.value_tier(10) == "low"
    assert engine.value_tier(70) == "medium"
    assert engine.value_tier(150) == "high"
    assert engine.value_tier(400) == "critical"


def test_threshold_engine_loads_config():
    engine = ThresholdEngine()
    assert engine.value_tier(10) == "low"
    assert engine.value_tier(400) == "critical"


def test_high_value_product_promotes_l4():
    engine = ApprovalEngine()
    payload = {
        "platform": "Miravia", "order_reference": "R", "sku": "iPhone 15",
        "reason": "r", "evidence": ["e"], "ai_recommendation": "a",
    }
    risk = engine.determine_risk(ApprovalType.RETURN_APPROVAL, payload, RiskLevel.L1)
    assert risk == RiskLevel.L4


def test_dispute_escalation_always_l5():
    engine = ApprovalEngine()
    payload = {
        "platform": "Miravia", "case_reference": "D", "deadline": "2026-10-15",
        "evidence_package": ["e"], "risk_level": "L1", "ai_recommendation": "Legal Threat",
    }
    risk = engine.determine_risk(ApprovalType.DISPUTE_APPROVAL, payload, RiskLevel.L2)
    assert risk == RiskLevel.L5


def test_payload_validation_missing_fields():
    engine = ApprovalEngine()
    with pytest.raises(ApprovalPayloadError):
        engine.validate_payload(
            ApprovalType.REFUND_APPROVAL, {"platform": "Miravia"}
        )


def test_payload_validation_ok():
    engine = ApprovalEngine()
    payload = {
        "platform": "Miravia", "order_reference": "RF", "refund_type": "full",
        "refund_amount": 10.0, "currency": "EUR", "risk_level": "L1", "ai_recommendation": "x",
    }
    engine.validate_payload(ApprovalType.REFUND_APPROVAL, payload)


def test_governance_refund_agent_forbidden():
    engine = ApprovalEngine()
    approval = Approval(approval_type=ApprovalType.REFUND_APPROVAL)
    with pytest.raises(GovernanceViolationException) as exc:
        engine.validate_governance(approval, "agent")
    assert exc.value.action == "approve_refund"


def test_governance_human_allowed():
    engine = ApprovalEngine()
    approval = Approval(approval_type=ApprovalType.REFUND_APPROVAL)
    engine.validate_governance(approval, "human")
