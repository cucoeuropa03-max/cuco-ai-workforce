"""Autonomous worker tests — the draft → approval → execute loop."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import (
    AgentMode,
    AgentStatus,
    ApprovalStatus,
    ApprovalType,
    CasePriority,
    CaseStatus,
    CaseType,
    HumanRole,
    RiskLevel,
)
from app.models.human_notification import HumanNotification
from app.models.human_user import HumanUser
from app.services.agent_reasoning_service import ReasoningResult
from app.services.worker import AutonomousWorker


class _FakeReasoning:
    """Returns a COMPLETED result without touching the LLM."""

    def __init__(self, status: str = "COMPLETED", recommendation_id: int = 1) -> None:
        self.status = status
        self.recommendation_id = recommendation_id

    def reason(self, db, *, case_id, task_type, agent_id=None, user_content=None,
               idempotency_key=None):
        return ReasoningResult(
            case_id=case_id, agent_id=agent_id, task_type=task_type,
            trace_id="trace-test", request_id="req-test", status=self.status,
            recommendation_id=self.recommendation_id, risk_level="L2", confidence=0.9,
            structured_output={"recommended_action": "collect evidence",
                               "draft_reply": "please send photos"},
        )


def _seed_case(db: Session, status: CaseStatus = CaseStatus.NEW, case_type: CaseType = CaseType.RETURN) -> Case:
    agent = Employee(
        employee_code="AGT-RET", name="Return Agent", department="Returns",
        status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
        responsibilities=["r"], restrictions=["x"],
    )
    db.add(agent)
    db.flush()
    db.add(HumanUser(user_code="LILI", name="Lili", email="lili@cucoeuropa.com",
                     role=HumanRole.APPROVER, status="ACTIVE"))
    db.flush()
    case = Case(
        case_number="CASE-T", title="test case", description="desc",
        platform="Miravia", case_type=case_type, risk_level=RiskLevel.L2,
        status=status, priority=CasePriority.NORMAL, assigned_agent="AGT-RET",
    )
    db.add(case)
    db.commit()
    return case


def test_worker_draft_phase_creates_approval_and_notification(db_engine):
    with Session(db_engine) as db:
        _seed_case(db)
        worker = AutonomousWorker(
            reasoning=_FakeReasoning(),
            approver_email="lili@cucoeuropa.com",
        )
        drafted = worker._draft_phase(db)

        assert drafted == 1
        approval = db.scalar(select(Approval).where(Approval.case_id.isnot(None)))
        assert approval is not None
        assert approval.status == ApprovalStatus.PENDING
        assert approval.approval_type == ApprovalType.EXECUTION_APPROVAL
        assert approval.assigned_reviewer == "LILI"
        notification = db.scalar(select(HumanNotification))
        assert notification is not None
        assert notification.human_user_id is not None
        case = db.get(Case, approval.case_id)
        assert case.status == CaseStatus.REVIEW


def test_worker_execute_phase_only_closes_execution_approval(db_engine):
    with Session(db_engine) as db:
        case = _seed_case(db)
        # An APPROVED refund approval must NOT be auto-executed by the worker.
        refund = Approval(
            approval_number="APR-T-RFD", approval_type=ApprovalType.REFUND_APPROVAL,
            title="refund", case_id=case.id, status=ApprovalStatus.APPROVED,
            risk_level=RiskLevel.L2, priority=CasePriority.NORMAL,
            requested_at=datetime.now(timezone.utc),
        )
        # An APPROVED execution approval SHOULD be executed.
        exec_approval = Approval(
            approval_number="APR-T-EXEC", approval_type=ApprovalType.EXECUTION_APPROVAL,
            title="exec", case_id=case.id, status=ApprovalStatus.APPROVED,
            risk_level=RiskLevel.L2, priority=CasePriority.NORMAL,
            requested_at=datetime.now(timezone.utc),
        )
        db.add(refund)
        db.add(exec_approval)
        db.commit()

        worker = AutonomousWorker(reasoning=_FakeReasoning())
        executed = worker._execute_phase(db)

        assert executed == 1
        db.refresh(case)
        assert case.status == CaseStatus.CLOSED
        # The refund approval is untouched (still APPROVED, not executed).
        db.refresh(refund)
        assert refund.decision != "EXECUTED"


def test_worker_draft_phase_skips_blocked_reasoning(db_engine):
    with Session(db_engine) as db:
        _seed_case(db)
        worker = AutonomousWorker(
            reasoning=_FakeReasoning(status="GOVERNANCE_VIOLATION", recommendation_id=None),
            approver_email="lili@cucoeuropa.com",
        )
        drafted = worker._draft_phase(db)

        assert drafted == 0
        assert db.scalar(select(Approval)) is None
