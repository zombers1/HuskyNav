from fastapi.testclient import TestClient

from app.main import app


def test_health_reports_api_availability() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "huskynav-api"}


def test_openapi_includes_health_endpoint() -> None:
    response = TestClient(app).get("/openapi.json")

    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]
