"""Tests for the FastAPI root and health-check endpoints."""

from fastapi.testclient import TestClient

from app.api.v1 import health as health_module
from app.main import create_app


def test_root_endpoint() -> None:
    """Verify root endpoint returns service discovery metadata."""
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "FinBridge AI API"
    assert body["health"] == "/api/v1/health"


def test_health_endpoint_when_database_connected(monkeypatch) -> None:
    """Verify /api/v1/health and /health/ready return 200 ok when DB probe succeeds."""
    monkeypatch.setattr(health_module, "check_database_connection", lambda: "connected")
    client = TestClient(create_app())

    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "timestamp" in data

    ready_res = client.get("/api/v1/health/ready")
    assert ready_res.status_code == 200


def test_health_endpoint_when_database_disconnected(monkeypatch) -> None:
    """Verify /health reports degraded and /health/ready returns 503 when DB is unreachable."""
    monkeypatch.setattr(health_module, "check_database_connection", lambda: "disconnected")
    client = TestClient(create_app())

    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "degraded"
    assert data["database"] == "disconnected"

    ready_res = client.get("/api/v1/health/ready")
    assert ready_res.status_code == 503

