"""Execution Risk Engine (Phase 10).

Risk only escalates — it never auto-downgrades. A case at L4/L5 keeps the
execution risk at or above the case risk (except pure-READ with policy support).
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.enums import RiskLevel
from app.models.execution_action_definition import ExecutionActionDefinition
from app.services import execution_config as config

_RISK_ORDER = {r: i for i, r in enumerate(["L1", "L2", "L3", "L4", "L5"])}


class RiskResult(BaseModel):
    effective_risk_level: RiskLevel
    approval_required: bool = False
    approval_type: str | None = None
    final_human_confirmation: bool = False
    dry_run_required: bool = False
    snapshot_required: bool = False
    verification_required: bool = False
    risk_reasons: list[str] = Field(default_factory=list)
    blocking_reasons: list[str] = Field(default_factory=list)


def _max(a: RiskLevel, b: RiskLevel) -> RiskLevel:
    return a if _RISK_ORDER[a.value] >= _RISK_ORDER[b.value] else b


class ExecutionRiskEngine:
    def evaluate(
        self,
        action: ExecutionActionDefinition,
        *,
        case_risk_level: RiskLevel | None = None,
        amount: float | None = None,
        irreversible: bool | None = None,
        external_communication: bool = False,
        financial_effect: bool = False,
        final_confirmation_context: bool = False,
    ) -> RiskResult:
        reasons: list[str] = []
        blocking: list[str] = []

        effective = action.risk_level
        reasons.append(f"base_risk={action.risk_level.value}")

        # Case risk floor.
        if case_risk_level is not None:
            if action.operation_type.value == "READ" and config.risk_rules_config().get(
                    "case_risk_floor", {}).get("read_exception", True):
                reasons.append("read_exception_allows_case_risk_bypass")
            else:
                if _RISK_ORDER[case_risk_level.value] > _RISK_ORDER[effective.value]:
                    effective = _max(effective, case_risk_level)
                    reasons.append(f"case_risk_floor={case_risk_level.value}")

        # Irreversibility -> at least L4.
        if irreversible is True or action.reversible is False:
            effective = _max(effective, RiskLevel.L4)
            reasons.append("irreversible_action_minimum_L4")

        # Financial effect -> at least L4; final confirmation -> L5.
        if amount is not None and amount > 0:
            effective = _max(effective, RiskLevel.L4)
            reasons.append("financial_effect_minimum_L4")
        if financial_effect and final_confirmation_context:
            effective = _max(effective, RiskLevel.L5)
            reasons.append("financial_final_confirmation_L5")

        # External communication.
        if external_communication:
            effective = _max(effective, RiskLevel.L4)
            reasons.append("external_communication_minimum_L4")

        # Final confirmation contexts are L5.
        if final_confirmation_context and action.operation_type.value in ("FINANCIAL", "SUBMIT", "CHANGE", "DELETE", "CLOSE"):
            effective = _max(effective, RiskLevel.L5)
            reasons.append("final_confirmation_context_L5")

        # Approval + human confirmation based on effective risk.
        approval_required = action.approval_required or _RISK_ORDER[effective.value] >= _RISK_ORDER["L4"]
        final_human_confirmation = action.final_human_confirmation or _RISK_ORDER[effective.value] >= _RISK_ORDER["L5"]

        return RiskResult(
            effective_risk_level=effective,
            approval_required=approval_required,
            approval_type=action.approval_type if approval_required else None,
            final_human_confirmation=final_human_confirmation,
            dry_run_required=action.dry_run_required or _RISK_ORDER[effective.value] >= _RISK_ORDER["L4"],
            snapshot_required=action.snapshot_required or _RISK_ORDER[effective.value] >= _RISK_ORDER["L4"],
            verification_required=action.verification_required or _RISK_ORDER[effective.value] >= _RISK_ORDER["L4"],
            risk_reasons=reasons,
            blocking_reasons=blocking,
        )
