"""Unit + integration tests for the Phase 5 Workflow Engine and config."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import (
    AgentMode,
    AgentStatus,
    CasePriority,
    CaseStatus,
    CaseType,
    RecommendationStatus,
    RiskLevel,
    SLALevel,
    WorkflowState,
)
from app.models.permission import Permission
from app.services.errors import GovernanceViolationException, InvalidTransitionError
from app.services.sla import SLAService
from app.services.workflow import WorkflowEngine
from app.services.workflow_config import WorkflowConfigService


# ---- config ---------------------------------------------------------------

def test_routing_rules():
    c = WorkflowConfigService()
    assert c.route("RETURN") == "AGT-RET"
    assert c.route("REFUND") == "AGT-RFD"
    assert c.route("DISPUTE") == "AGT-DSP"
    assert c.route("UNKNOWN") == "AGT-COO"
    assert c.route("OTHER") == "AGT-COO"


def test_state_transitions():
    c = WorkflowConfigService()
    assert "ASSIGNED" in c.allowed_transitions("CLASSIFIED")
    assert "APPROVAL_PENDING" in c.allowed_transitions("RECOMMENDATION_READY")
    assert "APPROVED" in c.allowed_transitions("APPROVAL_PENDING")
    assert c.allowed_transitions("CLOSED") == []


def test_sla_hours_and_evidence_templates():
    c = WorkflowConfigService()
    assert c.sla_hours("RETURN") == 48
    assert c.sla_hours("REFUND") == 24
    assert c.sla_hours("DISPUTE") == 12
    assert c.evidence_template("RETURN") == ["order", "photos", "reason"]
    assert c.evidence_template("REFUND") == ["order", "amount", "history"]
    assert c.evidence_template("DISPUTE") == ["order", "tracking", "chat history", "evidence files"]


def test_sla_service_levels():
    sla = SLAService()
    now = datetime.now(timezone.utc)
    assert sla.level(now - timedelta(hours=10), "RETURN", now) == SLALevel.NONE
    assert sla.level(now - timedelta(hours=30), "RETURN", now) == SLALevel.YELLOW
    assert sla.level(now - timedelta(hours=44), "RETURN", now) == SLALevel.RED
    assert sla.level(now - timedelta(hours=50), "RETURN", now) == SLALevel.CRITICAL


# ---- engine (in-memory DB) -------------------------------------------------

@pytest.fixture()
def workflow_case(db_engine):
    with Session(db_engine) as db:
        for code in [
            "CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "TASK_ASSIGN",
            "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW", "AUDIT_VIEW",
        ]:
            db.add(Permission(permission_code=code, name=code, description=""))
        db.flush()

        def mk(code, name, dept, codes):
            e = Employee(
                employee_code=code, name=name, department=dept,
                status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                responsibilities=[], restrictions=[],
            )
            db.add(e)
            db.flush()
            perms = {p.permission_code: p for p in db.scalars(select(Permission))}
            e.permissions = [perms[c] for c in codes]
            return e

        mk("AGT-COO", "AI COO", "Operations", ["CASE_VIEW", "CASE_ASSIGN", "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW"])
        mk("AGT-RET", "Return Agent", "Returns", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"])
        mk("AGT-RFD", "Refund Agent", "Refunds", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"])
        mk("AGT-DSP", "Dispute Agent", "Disputes", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"])
        case = Case(
            case_number="TMP-RET-1", title="Return order R-1", platform="Miravia",
            case_type=CaseType.RETURN, risk_level=RiskLevel.L2,
            status=CaseStatus.ASSIGNED, priority=CasePriority.NORMAL,
        )
        db.add(case)
        db.commit()
        db.refresh(case)
        return case.id


def _drive_to_recommendation(db, engine, case_id):
    wf = engine.start(db, case_id)
    wf = engine.collect_evidence(db, wf.id)
    for name in ["order", "photos", "reason"]:
        engine.provide_evidence(db, wf.id, name)
    engine.complete_evidence(db, wf.id)
    return engine.review_knowledge(db, wf.id, "return policy")


def test_start_routes_and_assigns(db_engine, workflow_case):
    with Session(db_engine) as db:
        wf = WorkflowEngine().start(db, workflow_case)
        assert wf.current_state == WorkflowState.ASSIGNED
        assert wf.assigned_agent == "AGT-RET"
        assert wf.sla_due_at is not None
        assert wf.escalation_level == 0


def test_invalid_transition_rejected(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = engine.start(db, workflow_case)
        with pytest.raises(InvalidTransitionError):
            engine.transition(db, wf.id, WorkflowState.APPROVED)


def test_escalate_reassigns_to_coo(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = engine.start(db, workflow_case)
        wf = engine.escalate(db, wf.id, "L4 risk")
        assert wf.assigned_agent == "AGT-COO"
        assert wf.escalation_level == 1


def test_evidence_checklist_and_complete(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = engine.start(db, workflow_case)
        detail = engine.detail(db, wf.id)
        assert [e.name for e in detail.evidence] == ["order", "photos", "reason"]
        wf = engine.collect_evidence(db, wf.id)
        assert wf.current_state == WorkflowState.COLLECTING_EVIDENCE
        for name in ["order", "photos", "reason"]:
            engine.provide_evidence(db, wf.id, name)
        wf = engine.complete_evidence(db, wf.id)
        assert wf.current_state == WorkflowState.KNOWLEDGE_REVIEW


def test_full_happy_path(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = _drive_to_recommendation(db, engine, workflow_case)
        assert wf.current_state == WorkflowState.RECOMMENDATION_READY

        wf = engine.submit_recommendation(
            db, wf.id, recommendation="Approve return", confidence=0.9, risk_level=RiskLevel.L2
        )
        assert wf.current_state == WorkflowState.APPROVAL_PENDING

        detail = engine.detail(db, wf.id)
        assert detail.recommendation is not None
        assert detail.recommendation.recommendation == "Approve return"

        wf = engine.decide(db, wf.id, decision="approve", actor_type="human", comment="ok")
        assert wf.current_state == WorkflowState.APPROVED

        wf = engine.execute(db, wf.id)
        assert wf.current_state == WorkflowState.EXECUTED

        wf = engine.close(db, wf.id)
        assert wf.current_state == WorkflowState.CLOSED


def test_agent_cannot_decide(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = _drive_to_recommendation(db, engine, workflow_case)
        wf = engine.submit_recommendation(
            db, wf.id, recommendation="Approve", confidence=0.9, risk_level=RiskLevel.L2
        )
        with pytest.raises(GovernanceViolationException):
            engine.decide(db, wf.id, decision="approve", actor_type="agent")


def test_lesson_trigger_on_modify(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = _drive_to_recommendation(db, engine, workflow_case)
        wf = engine.submit_recommendation(
            db, wf.id, recommendation="Approve return", confidence=0.9, risk_level=RiskLevel.L2
        )
        rec = engine.decide_recommendation(
            db, wf.id, status=RecommendationStatus.MODIFIED,
            decided_by="human-1", human_modification="Return window is actually 30 days",
            target_scope_code="CUCO-LESSONS",
        )
        assert rec.status == RecommendationStatus.MODIFIED
        lessons = engine.detail(db, wf.id).lesson_candidates
        assert len(lessons) == 1
        assert lessons[0].proposed_change_summary == "Return window is actually 30 days"


def test_close_with_lesson_pending(db_engine, workflow_case):
    with Session(db_engine) as db:
        engine = WorkflowEngine()
        wf = _drive_to_recommendation(db, engine, workflow_case)
        wf = engine.submit_recommendation(
            db, wf.id, recommendation="Approve", confidence=0.9, risk_level=RiskLevel.L2
        )
        engine.decide(db, wf.id, decision="approve", actor_type="human")
        engine.execute(db, wf.id)
        engine.decide_recommendation(
            db, wf.id, status=RecommendationStatus.MODIFIED,
            decided_by="human-1", human_modification="Changed rule",
        )
        wf = engine.close(db, wf.id)
        assert wf.current_state == WorkflowState.LESSON_PENDING
