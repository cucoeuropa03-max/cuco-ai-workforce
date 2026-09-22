"""API tests for the Case Management endpoints."""
from app.models.enums import CaseStatus


def _create_case(client, **overrides):
    resp = client.post("/api/v1/cases", json={"title": "Test case", **overrides})
    assert resp.status_code == 201, resp.text
    return resp.json()


def _set_status(client, case_id, status):
    resp = client.put(f"/api/v1/cases/{case_id}", json={"status": status})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_create_case(client):
    data = _create_case(client, title="Damaged product return")
    assert data["id"] is not None
    assert data["case_number"].startswith("CASE-")
    assert data["status"] == CaseStatus.NEW.value
    assert data["case_type"] == "OTHER"
    assert data["priority"] == "NORMAL"
    assert data["risk_level"] == "L1"


def test_list_and_get_case(client):
    a = _create_case(client, title="First")
    _create_case(client, title="Second")

    resp = client.get("/api/v1/cases")
    assert resp.status_code == 200
    assert resp.json()["total"] == 2

    resp = client.get(f"/api/v1/cases/{a['id']}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "First"


def test_list_filters(client):
    _create_case(client, title="Return A", case_type="RETURN")
    _create_case(client, title="Refund B", case_type="REFUND")

    assert client.get("/api/v1/cases", params={"case_type": "RETURN"}).json()["total"] == 1
    assert client.get("/api/v1/cases", params={"search": "Refund"}).json()["total"] == 1
    assert client.get("/api/v1/cases", params={"search": "NOMATCH"}).json()["total"] == 0


def test_update_case_creates_audit(client):
    data = _create_case(client, title="Before")
    case_id = data["id"]

    resp = client.put(f"/api/v1/cases/{case_id}", json={"title": "After"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "After"

    audit = client.get(f"/api/v1/cases/{case_id}/audit").json()
    actions = [a["action"] for a in audit]
    assert "CREATE" in actions
    assert "UPDATE" in actions


def test_assign_case(client):
    data = _create_case(client, title="Assign me")
    case_id = data["id"]

    resp = client.post(f"/api/v1/cases/{case_id}/assign", json={"assigned_agent": "agent-1"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["assigned_agent"] == "agent-1"
    assert body["status"] == CaseStatus.ASSIGNED.value


def test_close_case_from_new_rejected(client):
    data = _create_case(client, title="Cannot close")
    resp = client.post(f"/api/v1/cases/{data['id']}/close")
    assert resp.status_code == 400


def test_update_invalid_transition_rejected(client):
    data = _create_case(client, title="Jump")
    resp = client.put(f"/api/v1/cases/{data['id']}", json={"status": "CLOSED"})
    assert resp.status_code == 400


def test_close_case_valid_after_pipeline(client):
    data = _create_case(client, title="Closable")
    case_id = data["id"]

    for status in [
        "CLASSIFIED",
        "ASSIGNED",
        "COLLECTING_EVIDENCE",
        "REVIEW",
        "APPROVAL",
        "EXECUTION",
    ]:
        _set_status(client, case_id, status)

    resp = client.post(f"/api/v1/cases/{case_id}/close")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == CaseStatus.CLOSED.value
    assert body["closed_at"] is not None


def test_get_missing_case_404(client):
    assert client.get("/api/v1/cases/99999").status_code == 404
