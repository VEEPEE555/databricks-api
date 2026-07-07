import os

os.environ.setdefault("DATABRICKS_HOST", "https://example.azuredatabricks.net")

from fastapi.testclient import TestClient

from app.backend.api.deps import verify_token
from app.backend.main import app
from app.backend.models.schemas import RunStatusResponse
from app.backend.services import databricks_client

client = TestClient(app)


def test_missing_token_returns_401():
    resp = client.get("/api/v1/databricks/runs/1")
    assert resp.status_code == 401


def test_malformed_token_returns_401():
    resp = client.get(
        "/api/v1/databricks/runs/1",
        headers={"Authorization": "Bearer not-a-real-jwt"},
    )
    assert resp.status_code == 401


def test_valid_token_reaches_the_route(monkeypatch):
    app.dependency_overrides[verify_token] = lambda: {"sub": "test-user"}
    monkeypatch.setattr(
        databricks_client,
        "get_run_status",
        lambda run_id: RunStatusResponse(run_id=run_id, life_cycle_state="RUNNING"),
    )
    try:
        resp = client.get(
            "/api/v1/databricks/runs/1",
            headers={"Authorization": "Bearer irrelevant-once-overridden"},
        )
        assert resp.status_code == 200
        assert resp.json()["run_id"] == 1
    finally:
        app.dependency_overrides.pop(verify_token, None)
