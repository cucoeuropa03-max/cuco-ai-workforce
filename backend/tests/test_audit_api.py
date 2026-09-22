"""API tests for the Audit Log endpoints."""


def test_audit_list_and_detail(client):
    client.post("/api/v1/cases", json={"title": "Audited case"})

    resp = client.get("/api/v1/audit")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1

    audit_id = body["items"][0]["id"]
    resp = client.get(f"/api/v1/audit/{audit_id}")
    assert resp.status_code == 200
    assert resp.json()["entity_type"] == "case"


def test_audit_filter_by_entity(client):
    case = client.post("/api/v1/cases", json={"title": "Filtered"}).json()

    resp = client.get(
        "/api/v1/audit", params={"entity_type": "case", "entity_id": case["id"]}
    )
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


def test_audit_missing_404(client):
    assert client.get("/api/v1/audit/99999").status_code == 404
