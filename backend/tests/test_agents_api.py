"""API tests for the AI employee (agent) endpoints."""


def test_list_agents(client, seeded_org):
    resp = client.get("/api/v1/agents")
    assert resp.status_code == 200
    assert resp.json()["total"] == 4


def test_list_agents_filter_status(client, seeded_org):
    assert client.get("/api/v1/agents", params={"status": "ACTIVE"}).json()["total"] == 4
    assert client.get("/api/v1/agents", params={"status": "PAUSED"}).json()["total"] == 0


def test_get_agent_with_manager(client, seeded_org):
    resp = client.get(f"/api/v1/agents/{seeded_org['ret']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["employee_code"] == "AGT-RET"
    assert body["manager_name"] == "AI COO"
    assert body["mode"] == "HUMAN_CONTROLLED"


def test_get_permissions(client, seeded_org):
    resp = client.get(f"/api/v1/agents/{seeded_org['coo']}/permissions")
    assert resp.status_code == 200
    codes = {p["permission_code"] for p in resp.json()}
    assert {"CASE_VIEW", "CASE_ASSIGN", "APPROVAL_CREATE"} <= codes


def test_get_capabilities(client, seeded_org):
    resp = client.get(f"/api/v1/agents/{seeded_org['ret']}/capabilities")
    assert resp.status_code == 200
    body = resp.json()
    assert body["responsibilities"] == ["Handle Returns"]
    assert body["restrictions"] == ["No refunds"]


def test_update_status_creates_audit_and_timeline(client, seeded_org):
    resp = client.put(
        f"/api/v1/agents/{seeded_org['ret']}/status", json={"status": "PAUSED"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "PAUSED"

    timeline = client.get(f"/api/v1/agents/{seeded_org['ret']}/timeline").json()
    assert any(e["event_type"] == "STATUS_CHANGE" for e in timeline)

    audit = client.get("/api/v1/audit", params={"entity_type": "employee"}).json()
    assert audit["total"] >= 1


def test_get_agent_missing_404(client):
    assert client.get("/api/v1/agents/99999").status_code == 404
