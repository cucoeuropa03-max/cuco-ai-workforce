"""API tests for the Phase 5 Workflow Engine endpoints."""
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
    RiskLevel,
)
from app.models.permission import Permission


@pytest.fixture()
def workflow_org(db_engine):
    codes = [
        "CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "TASK_ASSIGN",
        "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW", "AUDIT_VIEW",
    ]
    with Session(db_engine) as db:
        for c in codes:
            db.add(Permission(permission_code=c, name=c, description=""))
        db.flush()

        def mk(code, name, dept, perm_codes):
            e = Employee(
                employee_code=code, name=name, department=dept,
                status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                responsibilities=[], restrictions=[],
            )
            db.add(e)
            db.flush()
            perms = {p.permission_code: p for p in db.scalars(select(Permission))}
            e.permissions = [perms[c] for c in perm_codes]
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


def _start(client, case_id):
    resp = client.post("/api/v1/workflows", json={"case_id": case_id})
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_start_workflow_routes_return(client, workflow_org):
    body = _start(client, workflow_org)
    assert body["current_state"] == "ASSIGNED"
    assert body["assigned_agent"] == "AGT-RET"


def test_get_workflow_detail(client, workflow_org):
    wf = _start(client, workflow_org)
    resp = client.get(f"/api/v1/workflows/{wf['id']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["workflow"]["current_state"] == "ASSIGNED"
    assert [e["name"] for e in body["evidence"]] == ["order", "photos", "reason"]
    assert len(body["events"]) >= 1


def test_invalid_transition_rejected_api(client, workflow_org):
    wf = _start(client, workflow_org)
    resp = client.post(
        f"/api/v1/workflows/{wf['id']}/transition",
        json={"to_state": "APPROVED"},
    )
    assert resp.status_code == 400


def test_escalate_api(client, workflow_org):
    wf = _start(client, workflow_org)
    resp = client.post(
        f"/api/v1/workflows/{wf['id']}/escalate", json={"reason": "L4 risk"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["assigned_agent"] == "AGT-COO"
    assert body["escalation_level"] == 1


def test_full_flow_api(client, workflow_org):
    wf = _start(client, workflow_org)
    wid = wf["id"]

    client.post(f"/api/v1/workflows/{wid}/collect-evidence")
    for name in ["order", "photos", "reason"]:
        resp = client.post(f"/api/v1/workflows/{wid}/evidence", json={"name": name})
        assert resp.status_code == 200, resp.text

    body = client.post(f"/api/v1/workflows/{wid}/complete-evidence").json()
    assert body["current_state"] == "KNOWLEDGE_REVIEW"

    body = client.post(
        f"/api/v1/workflows/{wid}/knowledge-review", json={"query": "return policy"}
    ).json()
    assert body["current_state"] == "RECOMMENDATION_READY"

    body = client.post(
        f"/api/v1/workflows/{wid}/recommendation",
        json={"recommendation": "Approve return", "confidence": 0.9, "risk_level": "L2"},
    ).json()
    assert body["current_state"] == "APPROVAL_PENDING"

    body = client.post(
        f"/api/v1/workflows/{wid}/decision",
        json={"decision": "approve", "actor_type": "human", "comment": "ok"},
    ).json()
    assert body["current_state"] == "APPROVED"

    body = client.post(f"/api/v1/workflows/{wid}/execute").json()
    assert body["current_state"] == "EXECUTED"

    body = client.post(f"/api/v1/workflows/{wid}/close").json()
    assert body["current_state"] == "CLOSED"


def test_agent_cannot_decide_api(client, workflow_org):
    wf = _start(client, workflow_org)
    wid = wf["id"]
    client.post(f"/api/v1/workflows/{wid}/collect-evidence")
    for name in ["order", "photos", "reason"]:
        client.post(f"/api/v1/workflows/{wid}/evidence", json={"name": name})
    client.post(f"/api/v1/workflows/{wid}/complete-evidence")
    client.post(f"/api/v1/workflows/{wid}/knowledge-review", json={"query": "return policy"})
    client.post(
        f"/api/v1/workflows/{wid}/recommendation",
        json={"recommendation": "Approve", "confidence": 0.9, "risk_level": "L2"},
    )
    resp = client.post(
        f"/api/v1/workflows/{wid}/decision",
        json={"decision": "approve", "actor_type": "agent"},
    )
    assert resp.status_code == 403


def test_lesson_candidate_flow_api(client, workflow_org):
    wf = _start(client, workflow_org)
    wid = wf["id"]
    client.post(f"/api/v1/workflows/{wid}/collect-evidence")
    for name in ["order", "photos", "reason"]:
        client.post(f"/api/v1/workflows/{wid}/evidence", json={"name": name})
    client.post(f"/api/v1/workflows/{wid}/complete-evidence")
    client.post(f"/api/v1/workflows/{wid}/knowledge-review", json={"query": "return policy"})
    client.post(
        f"/api/v1/workflows/{wid}/recommendation",
        json={"recommendation": "Approve", "confidence": 0.9, "risk_level": "L2"},
    )
    resp = client.post(
        f"/api/v1/workflows/{wid}/decide-recommendation",
        json={
            "status": "MODIFIED", "decided_by": "human-1",
            "human_modification": "Return window is 30 days",
            "target_scope_code": "CUCO-LESSONS",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "MODIFIED"

    lessons = client.get("/api/v1/lessons").json()
    assert lessons["total"] == 1
    candidate = lessons["items"][0]
    assert candidate["target_knowledge_scope"] == "CUCO-LESSONS"

    triaged = client.post(f"/api/v1/lessons/{candidate['id']}/triage", json={}).json()
    assert triaged["status"] == "TRIAGED"
    approved = client.post(
        f"/api/v1/lessons/{candidate['id']}/approve-for-proposal",
        json={"actor_type": "human"},
    ).json()
    assert approved["status"] == "APPROVED_FOR_KNOWLEDGE_PROPOSAL"


def test_case_workflow_endpoint(client, workflow_org):
    wf = _start(client, workflow_org)
    resp = client.get(f"/api/v1/cases/{workflow_org}/workflow")
    assert resp.status_code == 200
    assert resp.json()["workflow"]["id"] == wf["id"]


def test_sla_overdue_endpoint(client, workflow_org):
    _start(client, workflow_org)
    resp = client.get("/api/v1/sla/overdue")
    assert resp.status_code == 200
