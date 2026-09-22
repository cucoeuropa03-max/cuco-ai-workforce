"""Tests for the health endpoint and remaining placeholder routes."""
# /knowledge moved to /api/v1/knowledge in Phase 4; /learning moved to
# /api/v1/learning in Phase 6.
PLACEHOLDER_PATHS = [
    "/dashboard",
    "/employees",
    "/settings",
]


def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_placeholder_routes_return_501(client):
    for path in PLACEHOLDER_PATHS:
        resp = client.get(path)
        assert resp.status_code == 501, f"{path} should return 501, got {resp.status_code}"
