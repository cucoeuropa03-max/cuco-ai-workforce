"""Autonomous worker — the background scheduler that drives AI employees.

This is the ONLY component that runs the loop autonomously:
    poll → LLM draft → human approval → deterministic execution → notify.

Governance (see CLAUDE.md "Autonomous Operations"):
- The worker automates exactly two things: (1) generating a draft/recommendation
  through the governed LLM pipeline, and (2) executing a human-approved plan
  through the deterministic service layer.
- It NEVER approves, NEVER rejects, NEVER executes without a human decision, and
  NEVER lets an LLM perform an execution action — the LLM only drafts; a
  deterministic state transition performs the approved action.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.approval import Approval
from app.models.case import Case
from app.models.enums import (
    ApprovalStatus,
    ApprovalType,
    CasePriority,
    CaseStatus,
    CaseType,
    RiskLevel,
)
from app.models.human_user import HumanUser
from app.repositories.human_hub import HumanUserRepository
from app.schemas.approval import ApprovalCreate
from app.services.agent_reasoning_service import AgentReasoningService
from app.services.approval import ApprovalService
from app.services.audit import AuditService
from app.services.human_interaction_hub import ApprovalHub

logger = logging.getLogger(__name__)

_TASK_TYPE_BY_CASE_TYPE = {
    CaseType.RETURN: "RETURN_RECOMMENDATION",
    CaseType.REFUND: "REFUND_RECOMMENDATION",
    CaseType.DISPUTE: "DISPUTE_RESPONSE_DRAFT",
    CaseType.KNOWLEDGE: "CASE_CLASSIFICATION",
    CaseType.OTHER: "CASE_CLASSIFICATION",
}

# Approval statuses that mean "a human decision is still pending".
_IN_FLIGHT = [ApprovalStatus.PENDING, ApprovalStatus.UNDER_REVIEW, ApprovalStatus.APPROVED]


class AutonomousWorker:
    """Background loop: draft → human approval → deterministic execution."""

    def __init__(
        self,
        *,
        poll_interval_seconds: int | None = None,
        max_per_tick: int | None = None,
        approver_email: str | None = None,
        reasoning: AgentReasoningService | None = None,
        approvals: ApprovalService | None = None,
        approval_hub: ApprovalHub | None = None,
        audit: AuditService | None = None,
    ) -> None:
        self._poll_interval = poll_interval_seconds or settings.WORKER_POLL_INTERVAL_SECONDS
        self._max_per_tick = max_per_tick or settings.WORKER_MAX_PER_TICK
        self._approver_email = (approver_email or settings.WORKER_APPROVER_EMAIL or "").strip()
        self._reasoning = reasoning or AgentReasoningService()
        self._approvals = approvals or ApprovalService()
        self._approval_hub = approval_hub or ApprovalHub()
        self._audit = audit or AuditService()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ---- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="autonomous-worker", daemon=True,
        )
        self._thread.start()
        logger.info("autonomous worker started (interval=%ss)", self._poll_interval)

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=self._poll_interval + 5)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.run_once()
            except Exception:  # noqa: BLE001 — never let the loop die
                logger.exception("autonomous worker tick failed")
            self._stop.wait(self._poll_interval)

    # ---- one loop iteration -------------------------------------------------

    def run_once(self) -> dict:
        """Run a single poll → draft → execute cycle. Returns counts."""
        db = SessionLocal()
        try:
            drafted = self._draft_phase(db)
            executed = self._execute_phase(db)
            return {"drafted": drafted, "executed": executed}
        finally:
            db.close()

    # ---- draft phase -------------------------------------------------------

    def _draft_phase(self, db: Session) -> int:
        approver = self._approver(db)
        if approver is None:
            logger.warning("worker approver not configured; skipping draft phase")
            return 0

        in_flight = select(Approval.case_id).where(
            Approval.case_id.isnot(None),
            Approval.status.in_(_IN_FLIGHT),
            Approval.deleted_at.is_(None),
        )
        pending = db.scalars(
            select(Case)
            .where(
                Case.status.in_([CaseStatus.NEW, CaseStatus.CLASSIFIED, CaseStatus.ASSIGNED]),
                Case.deleted_at.is_(None),
                ~Case.id.in_(in_flight),
            )
            .order_by(Case.id)
            .limit(self._max_per_tick)
        ).all()

        count = 0
        for case in pending:
            try:
                if self._draft_case(db, case, approver):
                    count += 1
            except Exception as exc:  # noqa: BLE001 — keep going on the next case
                db.rollback()
                logger.warning("draft failed for case %s: %s", case.id, exc)
        return count

    def _draft_case(self, db: Session, case: Case, approver: HumanUser) -> bool:
        task_type = _TASK_TYPE_BY_CASE_TYPE.get(case.case_type, "CASE_CLASSIFICATION")
        try:
            result = self._reasoning.reason(
                db, case_id=case.id, task_type=task_type, agent_id=None,
                idempotency_key=f"worker-{case.id}",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("worker reasoning failed for case %s: %s", case.id, exc)
            return False
        db.commit()

        if result.status != "COMPLETED" or not result.recommendation_id:
            logger.info("case %s reasoning status=%s; not drafting", case.id, result.status)
            return False

        output = result.structured_output or {}
        summary = output.get("recommended_action") or "AI draft ready for human review"
        payload = {
            "case_id": case.id,
            "recommendation_id": result.recommendation_id,
            "task_type": task_type,
            "risk_level": result.risk_level or (case.risk_level.value if case.risk_level else "L1"),
            "recommended_action": summary,
            "draft_reply": output.get("draft_reply"),
        }
        risk = self._to_risk(result.risk_level) or case.risk_level or RiskLevel.L1

        approval = self._approvals.create(db, ApprovalCreate(
            approval_type=ApprovalType.EXECUTION_APPROVAL,
            title=f"Review AI draft — {case.case_number}",
            summary=summary,
            case_id=case.id,
            created_by_agent=case.assigned_agent,
            assigned_reviewer=approver.user_code,
            risk_level=risk,
            priority=case.priority or CasePriority.NORMAL,
            payload=payload,
        ))
        self._approval_hub.request_approval(db, approval.id, approver.id)

        case.status = CaseStatus.REVIEW
        self._audit.record(db, entity_type="case", entity_id=case.id,
                           action="WORKER_DRAFT_SUBMITTED_FOR_APPROVAL",
                           after={"approval_id": approval.id,
                                  "recommendation_id": result.recommendation_id})
        db.commit()
        return True

    # ---- execute phase -----------------------------------------------------

    def _execute_phase(self, db: Session) -> int:
        # Only execute approvals the worker itself created (EXECUTION_APPROVAL).
        # Refund/dispute/knowledge approvals are never auto-executed here — those
        # actions remain off-limits regardless of approval state.
        approved = db.scalars(
            select(Approval).join(Case, Approval.case_id == Case.id).where(
                Approval.status == ApprovalStatus.APPROVED,
                Approval.approval_type == ApprovalType.EXECUTION_APPROVAL,
                Approval.deleted_at.is_(None),
                Case.status != CaseStatus.CLOSED,
            )
        ).all()

        count = 0
        for approval in approved:
            try:
                if self._execute_approved(db, approval):
                    count += 1
            except Exception as exc:  # noqa: BLE001
                db.rollback()
                logger.warning("execute failed for approval %s: %s", approval.id, exc)
        return count

    def _execute_approved(self, db: Session, approval: Approval) -> bool:
        case = db.get(Case, approval.case_id) if approval.case_id else None
        if case is None:
            return False

        # Deterministic execution of the human-approved plan. The LLM is NOT
        # involved here: the human decision already bound the exact action.
        case.status = CaseStatus.CLOSED
        case.closed_at = datetime.now(timezone.utc)
        approval.decision = "EXECUTED"
        self._audit.record(db, entity_type="approval", entity_id=approval.id,
                           action="WORKER_EXECUTED_APPROVED_ACTION",
                           after={"case_id": case.id, "approval_id": approval.id,
                                  "executed_at": datetime.now(timezone.utc).isoformat()})
        db.commit()
        logger.info("executed approved action for approval %s (case %s)", approval.id, case.id)
        return True

    # ---- helpers -----------------------------------------------------------

    def _approver(self, db: Session) -> HumanUser | None:
        if not self._approver_email:
            return None
        repo = HumanUserRepository()
        user = db.scalar(select(HumanUser).where(
            HumanUser.email == self._approver_email, HumanUser.deleted_at.is_(None)))
        if user is not None:
            return user
        return repo.get_by_code(db, settings.WORKER_APPROVER_CODE or "LILI")

    @staticmethod
    def _to_risk(value: str | None) -> RiskLevel | None:
        if not value:
            return None
        try:
            return RiskLevel(value)
        except ValueError:
            return None
