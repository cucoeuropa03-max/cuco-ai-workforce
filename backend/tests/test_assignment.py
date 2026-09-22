"""Tests for the Assignment Engine and case assignment."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_timeline import AgentTimeline
from app.models.case import Case
from app.models.enums import CaseStatus, CaseType
from app.services.agent import AgentService
from app.services.assignment import AssignmentEngine


def test_engine_resolve():
    engine = AssignmentEngine(
        rules={
            "RETURN": "AGT-RET",
            "REFUND": "AGT-RFD",
            "DISPUTE": "AGT-DSP",
            "UNKNOWN": "AGT-COO",
        }
    )
    assert engine.resolve(CaseType.RETURN) == "AGT-RET"
    assert engine.resolve(CaseType.REFUND) == "AGT-RFD"
    assert engine.resolve(CaseType.DISPUTE) == "AGT-DSP"
    assert engine.resolve("KNOWLEDGE") == "AGT-COO"
    assert engine.resolve("SOMETHING") == "AGT-COO"


def test_engine_loads_config_file():
    engine = AssignmentEngine()
    assert engine.resolve(CaseType.RETURN) == "AGT-RET"
    assert engine.resolve(CaseType.DISPUTE) == "AGT-DSP"


def test_assign_case(db_engine, seeded_org):
    with Session(db_engine) as db:
        case = Case(
            case_number="TMP-1",
            title="Return order",
            case_type=CaseType.RETURN,
            status=CaseStatus.NEW,
        )
        db.add(case)
        db.flush()
        case.case_number = f"CASE-{case.id}"
        db.commit()
        case_id = case.id

    with Session(db_engine) as db:
        case = db.get(Case, case_id)
        AgentService().assign_case(db, case)
        assert case.assigned_agent == "Return Agent"
        assert case.status == CaseStatus.ASSIGNED

        entries = db.scalars(
            select(AgentTimeline).where(AgentTimeline.employee_id == seeded_org["ret"])
        ).all()
        assert any(e.event_type.value == "CASE_ASSIGNMENT" for e in entries)
