"""API tests for the Task endpoints."""
from app.models.enums import TaskStatus


def _create_case(client, title="Case for task"):
    resp = client.post("/api/v1/cases", json={"title": title})
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_task(client):
    case = _create_case(client)
    resp = client.post(
        "/api/v1/tasks", json={"case_id": case["id"], "title": "Do something"}
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["task_number"].startswith("TASK-")
    assert data["status"] == TaskStatus.OPEN.value


def test_create_task_missing_case_404(client):
    resp = client.post("/api/v1/tasks", json={"case_id": 99999, "title": "X"})
    assert resp.status_code == 404


def test_list_tasks_by_case(client):
    case = _create_case(client)
    client.post("/api/v1/tasks", json={"case_id": case["id"], "title": "T1"})
    client.post("/api/v1/tasks", json={"case_id": case["id"], "title": "T2"})

    resp = client.get("/api/v1/tasks", params={"case_id": case["id"]})
    assert resp.status_code == 200
    assert resp.json()["total"] == 2


def test_complete_task(client):
    case = _create_case(client)
    task = client.post(
        "/api/v1/tasks", json={"case_id": case["id"], "title": "Finish"}
    ).json()

    resp = client.post(f"/api/v1/tasks/{task['id']}/complete")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == TaskStatus.DONE.value
    assert body["completed_at"] is not None


def test_complete_task_twice_rejected(client):
    case = _create_case(client)
    task = client.post(
        "/api/v1/tasks", json={"case_id": case["id"], "title": "Finish"}
    ).json()

    assert client.post(f"/api/v1/tasks/{task['id']}/complete").status_code == 200
    assert client.post(f"/api/v1/tasks/{task['id']}/complete").status_code == 400


def test_task_audit(client):
    case = _create_case(client)
    task = client.post(
        "/api/v1/tasks", json={"case_id": case["id"], "title": "Audit me"}
    ).json()
    client.put(f"/api/v1/tasks/{task['id']}", json={"title": "Updated"})

    audit = client.get(f"/api/v1/tasks/{task['id']}/audit").json()
    actions = [a["action"] for a in audit]
    assert "CREATE" in actions
    assert "UPDATE" in actions
