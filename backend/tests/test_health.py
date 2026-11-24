from fastapi.testclient import TestClient


def test_health_ok(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "redis": "ok"}


def test_openapi_docs_paths(client: TestClient) -> None:
    assert client.get("/api/docs").status_code == 200
    assert client.get("/api/redoc").status_code == 200
    schema = client.get("/api/openapi.json").json()
    assert schema["info"]["title"] == "TalentDesk API"
    assert "/api/auth/login" in schema["paths"]
