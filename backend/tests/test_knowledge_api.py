"""API tests for the Phase 4 knowledge integration (search + publication)."""
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.approval import Approval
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
def knowledge_org(db_engine):
    codes = [
        "CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "TASK_ASSIGN",
        "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW", "AUDIT_VIEW",
    ]
    with Session(db_engine) as db:
        perms = {c: Permission(permission_code=c, name=c, description="") for c in codes}
        for p in perms.values():
            db.add(p)
        db.flush()

        def mk(code, name, dept, perm_codes, manager=None):
            e = Employee(
                employee_code=code, name=name, department=dept,
                status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                responsibilities=[], restrictions=[],
            )
            db.add(e)
            db.flush()
            e.permissions = [perms[c] for c in perm_codes]
            if manager is not None:
                e.manager = manager
            return e

        coo = mk("AGT-COO", "AI COO", "Operations",
                 ["CASE_VIEW", "CASE_ASSIGN", "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW"])
        ret = mk("AGT-RET", "Return Agent", "Returns",
                 ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        rfd = mk("AGT-RFD", "Refund Agent", "Refunds",
                 ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        dsp = mk("AGT-DSP", "Dispute Agent", "Disputes",
                 ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW"], manager=coo)
        nok = mk("AGT-NOK", "No Knowledge Agent", "Ops", ["CASE_VIEW"])
        db.commit()
        return {"coo": coo.id, "ret": ret.id, "rfd": rfd.id, "dsp": dsp.id, "nok": nok.id}


def _create_case(db_engine, case_type="RETURN", platform="Miravia"):
    with Session(db_engine) as db:
        case = Case(
            case_number=f"TMP-{uuid4().hex[:8]}",
            title=f"Case {case_type}",
            platform=platform,
            case_type=CaseType(case_type),
            risk_level=RiskLevel.L2,
            status=CaseStatus.ASSIGNED,
            priority=CasePriority.NORMAL,
        )
        db.add(case)
        db.commit()
        db.refresh(case)
        return case.id


def _search(client, agent_id, question, **extra):
    body = {"agent_id": agent_id, "original_question": question}
    body.update(extra)
    return client.post("/api/v1/knowledge/search", json=body)


# ---- integration surface --------------------------------------------------

def test_weknora_health(client):
    resp = client.get("/api/v1/integrations/weknora/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "MOCK"
    assert body["available"] is True


def test_weknora_knowledge_bases(client):
    resp = client.get("/api/v1/integrations/weknora/knowledge-bases")
    assert resp.status_code == 200
    assert len(resp.json()) == 14


# ---- scope enforcement ----------------------------------------------------

def test_search_requires_knowledge_view(client, knowledge_org):
    resp = _search(client, knowledge_org["nok"], "return")
    assert resp.status_code == 403


def test_return_agent_scope_limited(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "return policy")
    assert resp.status_code == 200
    body = resp.json()
    applied = set(body["applied_scopes"])
    assert "CUCO-DISPUTES" not in applied
    assert "CUCO-RISK-POLICIES" not in applied
    assert "CUCO-RETURNS" in applied


def test_refund_agent_cannot_access_dispute(client, knowledge_org):
    resp = _search(client, knowledge_org["rfd"], "dispute")
    assert resp.status_code == 200
    body = resp.json()
    assert "CUCO-DISPUTES" not in set(body["applied_scopes"])
    assert all(h["scope_code"] != "CUCO-DISPUTES" for h in body["hits"])


def test_dispute_agent_accesses_dispute(client, knowledge_org):
    resp = _search(client, knowledge_org["dsp"], "dispute")
    assert resp.status_code == 200
    body = resp.json()
    assert "CUCO-DISPUTES" in set(body["applied_scopes"])
    assert any(h["scope_code"] == "CUCO-DISPUTES" for h in body["hits"])


def test_coo_accesses_all_scopes(client, knowledge_org):
    resp = _search(client, knowledge_org["coo"], "return")
    assert resp.status_code == 200
    assert len(resp.json()["applied_scopes"]) == 14


# ---- status classification ------------------------------------------------

def test_under_review_filtered(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "UNDERREVIEW")
    body = resp.json()
    assert body["status"] == "NO_RELIABLE_KNOWLEDGE"
    assert body["hits"] == []


def test_no_knowledge(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "EMPTY")
    body = resp.json()
    assert body["status"] == "NO_RELIABLE_KNOWLEDGE"
    assert body["hits"] == []


def test_conflict(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "CONFLICT")
    body = resp.json()
    assert body["status"] == "KNOWLEDGE_CONFLICT"
    assert len(body["hits"]) == 2
    assert all(h["conflicting"] for h in body["hits"])


def test_unavailable_does_not_fabricate(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "UNAVAILABLE")
    body = resp.json()
    assert body["status"] == "KNOWLEDGE_SERVICE_UNAVAILABLE"
    assert body["hits"] == []


def test_out_of_scope_hit_is_filtered(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "FORBIDDEN")
    body = resp.json()
    assert body["status"] == "NO_RELIABLE_KNOWLEDGE"
    assert body["hits"] == []


# ---- snapshots, dedup, audit ----------------------------------------------

def test_snapshot_saved(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "return policy")
    body = resp.json()
    assert body["status"] == "SUCCESS"
    assert len(body["references"]) >= 1
    assert all(r["content_hash"] for r in body["references"])
    ref_id = body["references"][0]["id"]
    get_resp = client.get(f"/api/v1/knowledge/references/{ref_id}")
    assert get_resp.status_code == 200


def test_duplicate_references_deduped(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "DUPLICATE")
    body = resp.json()
    assert len(body["references"]) == 1


def test_search_creates_audit(client, knowledge_org):
    _search(client, knowledge_org["ret"], "return policy")
    audit = client.get("/api/v1/audit", params={"entity_type": "knowledge_query", "limit": 200})
    actions = [a["action"] for a in audit.json()["items"]]
    assert "KNOWLEDGE_SEARCHED" in actions


def test_access_denied_creates_audit(client, knowledge_org):
    _search(client, knowledge_org["nok"], "return")
    audit = client.get("/api/v1/audit", params={"entity_type": "employee", "limit": 200})
    actions = [a["action"] for a in audit.json()["items"]]
    assert "KNOWLEDGE_ACCESS_DENIED" in actions


def test_api_key_never_in_response(client, knowledge_org):
    resp = _search(client, knowledge_org["ret"], "return policy")
    text = resp.text
    assert "api_key" not in text.lower()
    assert "WEKNORA_API_KEY" not in text


# ---- case detail knowledge ------------------------------------------------

def test_case_knowledge_returns_references(client, knowledge_org, db_engine):
    case_id = _create_case(db_engine, "RETURN", "Miravia")
    _search(client, knowledge_org["ret"], "return policy", case_id=case_id)
    resp = client.get(f"/api/v1/cases/{case_id}/knowledge")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["references"]) >= 1
    assert len(body["queries"]) >= 1


# ---- publication governance ------------------------------------------------

def _proposal(client, agent_id, **extra):
    body = {
        "agent_id": agent_id,
        "target_scope_code": "CUCO-LESSONS",
        "operation_type": "PUBLISH",
        "title": "New lesson",
        "change_summary": "Add a new lesson",
        "new_content": "Approved lesson body.",
        "risk_level": "L1",
    }
    body.update(extra)
    resp = client.post("/api/v1/knowledge/change-proposals", json=body)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _approve(client, approval_id):
    resp = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        json={"actor_type": "human", "comment": "ok"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_publish_before_approval_rejected(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": proposal["approval"]["id"], "actor_type": "human"},
    )
    assert resp.status_code == 403


def test_agent_cannot_publish(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    _approve(client, proposal["approval"]["id"])
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": proposal["approval"]["id"], "actor_type": "agent"},
    )
    assert resp.status_code == 403


def test_write_disabled_rejected(client, knowledge_org):
    proposal = _proposal(client, knowledge_org["coo"])
    _approve(client, proposal["approval"]["id"])
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": proposal["approval"]["id"], "actor_type": "human"},
    )
    assert resp.status_code == 403


def test_approved_human_publication_succeeds(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    _approve(client, proposal["approval"]["id"])
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": proposal["approval"]["id"], "actor_type": "human", "published_by": "human-1"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "PUBLISHED"
    assert body["external_operation_id"]


def test_payload_change_rejected(client, knowledge_org, db_engine, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    approval_id = proposal["approval"]["id"]
    _approve(client, approval_id)
    # Tamper with the approved payload after the fact.
    with Session(db_engine) as db:
        approval = db.get(Approval, approval_id)
        approval.payload = {**approval.payload, "new_content": "TAMPERED CONTENT"}
        db.commit()
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": approval_id, "actor_type": "human"},
    )
    assert resp.status_code == 403


def test_idempotent_republish(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    approval_id = proposal["approval"]["id"]
    _approve(client, approval_id)
    first = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": approval_id, "actor_type": "human"},
    ).json()
    second = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": approval_id, "actor_type": "human"},
    ).json()
    assert first["status"] == "PUBLISHED"
    assert second["id"] == first["id"]
    assert second["external_operation_id"] == first["external_operation_id"]


def test_retry_requires_human(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"])
    pub_id = proposal["publication"]["id"]
    resp = client.post(
        f"/api/v1/knowledge/publications/{pub_id}/retry",
        json={"actor_type": "agent"},
    )
    assert resp.status_code == 403


def test_publish_failure_recorded(client, knowledge_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    proposal = _proposal(client, knowledge_org["coo"], new_content="FAIL content")
    approval_id = proposal["approval"]["id"]
    _approve(client, approval_id)
    resp = client.post(
        "/api/v1/knowledge/publications",
        json={"approval_id": approval_id, "actor_type": "human"},
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "FAILED"
    assert resp.json()["error_code"]
