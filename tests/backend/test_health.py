import os

os.environ.setdefault("DATABRICKS_HOST", "https://example.azuredatabricks.net")

from fastapi.testclient import TestClient

from app.backend.main import app

client = TestClient(app)


def test_liveness():
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_readiness():
    resp = client.get("/readyz")
    assert resp.status_code == 200
