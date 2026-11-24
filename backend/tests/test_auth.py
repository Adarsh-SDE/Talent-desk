from app.seed import RECRUITER_EMAIL, VIEWER_EMAIL
from fastapi.testclient import TestClient


def test_login_returns_usable_token(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        data={"username": RECRUITER_EMAIL, "password": "Recruiter123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json() == {"id": 1, "email": RECRUITER_EMAIL, "role": "recruiter"}


def test_bad_password_and_missing_token_return_401(client: TestClient) -> None:
    bad = client.post(
        "/api/auth/login", data={"username": RECRUITER_EMAIL, "password": "wrong"}
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "invalid_credentials"

    missing = client.get("/api/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"


def test_viewer_can_read_own_user(client: TestClient, viewer_headers: dict[str, str]) -> None:
    response = client.get("/api/auth/me", headers=viewer_headers)
    assert response.status_code == 200
    assert response.json()["email"] == VIEWER_EMAIL


def test_tampered_token_rejected(client: TestClient) -> None:
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401
