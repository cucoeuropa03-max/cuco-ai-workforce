"""API tests for the Approval Center endpoints."""


def _create_return_approval(client, **overrides):
    payload = {
        "approval_type": "RETURN_APPROVAL",
        "title": "Return approval",
        "payload": {
            "platform": "Miravia",
            "order_reference": "R-1000",
            "sku": "SKU-1",
            "reason": "Damaged",
            "evidence": ["photo.jpg"],
            "ai_recommendation": "Approve return",
        },
    }
    payload.update(overrides)
    resp = client.post("/api/v1/approvals", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_refund_approval(client):
    resp = client.post(
        "/api/v1/approvals",
        json={
            "approval_type": "REFUND_APPROVAL",
            "title": "Refund approval",
            "payload": {
                "platform": "Miravia",
                "order_reference": "RF-2000",
                "refund_type": "full",
                "refund_amount": 50.0,
                "currency": "EUR",
                "risk_level": "L2",
                "ai_recommendation": "Approve refund",
            },
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_approval(client):
    data = _create_return_approval(client, title="Damaged return")
    assert data["approval_number"].startswith("APR-")
    assert data["status"] == "PENDING"
    assert data["approval_type"] == "RETURN_APPROVAL"


def test_create_approval_missing_payload(client):
    resp = client.post(
        "/api/v1/approvals",
        json={"approval_type": "RETURN_APPROVAL", "title": "X", "payload": {}},
    )
    assert resp.status_code == 400


def test_approve(client):
    data = _create_return_approval(client)
    resp = client.post(
        f"/api/v1/approvals/{data['id']}/approve",
        json={"actor_type": "human", "comment": "ok"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "APPROVED"
    assert body["decision"] == "APPROVED"
    assert body["approved_at"] is not None


def test_reject(client):
    data = _create_return_approval(client)
    resp = client.post(
        f"/api/v1/approvals/{data['id']}/reject", json={"actor_type": "human"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "REJECTED"


def test_need_info(client):
    data = _create_return_approval(client)
    resp = client.post(
        f"/api/v1/approvals/{data['id']}/need-info",
        json={"actor_type": "human", "comment": "need more evidence"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "NEED_INFORMATION"


def test_governance_agent_cannot_approve(client):
    data = _create_return_approval(client)
    resp = client.post(
        f"/api/v1/approvals/{data['id']}/approve", json={"actor_type": "agent"}
    )
    assert resp.status_code == 403
    history = client.get(f"/api/v1/approvals/{data['id']}/history").json()
    assert any(a["action"] == "GOVERNANCE_VIOLATION" for a in history)


def test_governance_refund_agent_rejected(client):
    data = _create_refund_approval(client)
    resp = client.post(
        f"/api/v1/approvals/{data['id']}/approve", json={"actor_type": "agent"}
    )
    assert resp.status_code == 403


def test_expiration(client):
    resp = client.post(
        "/api/v1/approvals",
        json={
            "approval_type": "RETURN_APPROVAL",
            "title": "Will expire",
            "expires_at": "2020-01-01T00:00:00Z",
            "payload": {
                "platform": "M",
                "order_reference": "R",
                "sku": "S",
                "reason": "r",
                "evidence": ["e"],
                "ai_recommendation": "a",
            },
        },
    )
    approval_id = resp.json()["id"]
    resp = client.get(f"/api/v1/approvals/{approval_id}")
    assert resp.json()["status"] == "EXPIRED"


def test_history(client):
    data = _create_return_approval(client)
    client.post(f"/api/v1/approvals/{data['id']}/approve", json={"actor_type": "human"})
    history = client.get(f"/api/v1/approvals/{data['id']}/history").json()
    actions = [a["action"] for a in history]
    assert "APPROVAL_CREATED" in actions
    assert "APPROVAL_APPROVED" in actions


def test_list_filter(client):
    _create_return_approval(client)
    resp = client.get("/api/v1/approvals", params={"approval_type": "RETURN_APPROVAL"})
    assert resp.json()["total"] >= 1
