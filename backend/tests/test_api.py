import os

from fastapi.testclient import TestClient

os.environ["VHA_API_KEY"] = "test-secret"
from app.main import app, TASKS  # noqa: E402

client = TestClient(app)


def setup_function():
    TASKS.clear()


def test_public_health_does_not_expose_secrets():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "secret" not in response.text


def test_javis_health_is_mock_only():
    response = client.get("/api/integrations/javis/health")
    assert response.status_code == 200
    assert response.json() == {"configured": "false", "connected": "false", "mode": "mock"}


def test_task_requires_api_key():
    response = client.post("/api/ai/tasks", json={"capability": "translator", "input": {"text": "hello"}})
    assert response.status_code == 401


def test_create_and_read_mock_task():
    headers = {"X-VHA-API-Key": "test-secret"}
    created = client.post(
        "/api/ai/tasks",
        headers=headers,
        json={"capability": "translator", "input": {"text": "hello", "target_language": "hi"}},
    )
    assert created.status_code == 202
    task_id = created.json()["task_id"]
    fetched = client.get(f"/api/ai/tasks/{task_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["result"]["mode"] == "mock"


def test_unknown_capability_is_rejected():
    response = client.post(
        "/api/ai/tasks",
        headers={"X-VHA-API-Key": "test-secret"},
        json={"capability": "shell", "input": {"command": "whoami"}},
    )
    assert response.status_code == 422


def test_unknown_task_is_not_found():
    response = client.get("/api/ai/tasks/not-a-real-task", headers={"X-VHA-API-Key": "test-secret"})
    assert response.status_code == 404
