"""Phase 12 Autonomous Operations Center tests."""
from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.models.agent_contract import AgentContract
from app.models.enums import (
    CollaborationRequestStatus,
    CollaborationRequestType,
    OperationalGoalStatus,
    OperationalMemoryKind,
    OperationalPlanType,
    ReviewPeriod,
)
from app.services.autonomous_ops import (
    CollaborationService,
    CommandCenterService,
    ContractService,
    GoalService,
    ObservationService,
    OperationalMemoryService,
    PlanningService,
    QueueService,
    ReviewService,
    StrategyService,
)


def _seed_contracts(db: Session) -> None:
    if ContractService().list(db):
        return
    db.add(AgentContract(agent_code="AGT-RFD", target_agent_code="AGT-RET",
                         allowed_interactions=["INFORMATION_REQUEST"], enabled=True))
    db.add(AgentContract(agent_code="AGT-RFD", target_agent_code="AGT-COO",
                         allowed_interactions=["ESCALATION", "EXECUTION_SUPPORT"], enabled=True))
    db.commit()


def test_goal_create_and_status(db_engine):
    with Session(db_engine) as db:
        goal = GoalService().create(db, title="Reduce refund SLA", goal_owner="AGT-COO",
                                    target_metrics={"avg_hours": 20})
        assert goal.status == OperationalGoalStatus.NEW
        goal = GoalService().set_status(db, goal.id, OperationalGoalStatus.ACTIVE)
        assert goal.status == OperationalGoalStatus.ACTIVE


def test_operational_memory(db_engine):
    with Session(db_engine) as db:
        m = OperationalMemoryService().record(
            db, memory_kind=OperationalMemoryKind.OPEN_RISK, subject="refund backlog")
        assert m.id is not None


def test_contract_enforcement(db_engine):
    with Session(db_engine) as db:
        _seed_contracts(db)
        service = CollaborationService()
        # Allowed interaction succeeds.
        r = service.request(db, requester_agent_code="AGT-RFD", requester_agent_id=None,
                            target_agent_code="AGT-RET",
                            request_type=CollaborationRequestType.INFORMATION_REQUEST,
                            case_id=None, summary="need return evidence")
        assert r.status == CollaborationRequestStatus.OPEN
        # Non-allowed interaction is blocked.
        with pytest.raises(PermissionError):
            service.request(db, requester_agent_code="AGT-RFD", requester_agent_id=None,
                            target_agent_code="AGT-RET",
                            request_type=CollaborationRequestType.ESCALATION,
                            case_id=None, summary="escalate")


def test_collaboration_resolve(db_engine):
    with Session(db_engine) as db:
        _seed_contracts(db)
        service = CollaborationService()
        r = service.request(db, requester_agent_code="AGT-RFD", requester_agent_id=None,
                            target_agent_code="AGT-COO",
                            request_type=CollaborationRequestType.ESCALATION,
                            case_id=None, summary="escalate")
        r = service.resolve(db, r.id, CollaborationRequestStatus.RESOLVED)
        assert r.status == CollaborationRequestStatus.RESOLVED


def test_planning(db_engine):
    with Session(db_engine) as db:
        p = PlanningService().create(db, plan_type=OperationalPlanType.RISK_MITIGATION_PLAN,
                                     subject="mitigate dispute risk")
        assert p.status == "DRAFT"


def test_queue_and_observation(db_engine):
    with Session(db_engine) as db:
        queues = QueueService().snapshot(db)
        assert "approval_queue" in queues
        observation = ObservationService().snapshot(db)
        assert "sla_at_risk" in observation


def test_strategy_and_review(db_engine):
    with Session(db_engine) as db:
        recs = StrategyService().recommendations(db)
        assert isinstance(recs, list)
        review = ReviewService().generate(db, ReviewPeriod.DAILY)
        assert review.review_period == ReviewPeriod.DAILY


def test_command_center(db_engine):
    with Session(db_engine) as db:
        GoalService().create(db, title="Goal X", goal_owner="AGT-COO")
        snapshot = CommandCenterService().snapshot(db)
        assert "goals" in snapshot
        assert "queues" in snapshot


def test_api_command_center(client):
    resp = client.get("/api/v1/operations/command-center")
    assert resp.status_code == 200


def test_api_goals(client):
    resp = client.get("/api/v1/operations/goals")
    assert resp.status_code == 200
