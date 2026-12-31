from fastapi.testclient import TestClient

from tests.conftest import USER_EMAIL, USER_PASSWORD

NEW_USER = {"username": "asha_v", "email": "asha@example.com", "password": "StrongPass@123"}


def test_register_then_login(client: TestClient) -> None:
    registered = client.post("/api/auth/register", json=NEW_USER)
    assert registered.status_code == 201
    assert registered.json()["message"] == "Registration successful"

    logged_in = client.post(
        "/api/auth/login", json={"email": NEW_USER["email"], "password": NEW_USER["password"]}
    )
    assert logged_in.status_code == 200
    assert logged_in.json()["role"] == "USER"


def test_duplicate_email_is_a_conflict(client: TestClient) -> None:
    duplicate = {**NEW_USER, "email": USER_EMAIL.upper()}
    response = client.post("/api/auth/register", json=duplicate)
    assert response.status_code == 409


def test_duplicate_username_is_a_conflict(client: TestClient) -> None:
    response = client.post("/api/auth/register", json={**NEW_USER, "username": "SAMI"})
    assert response.status_code == 409


def test_weak_password_is_rejected(client: TestClient) -> None:
    response = client.post("/api/auth/register", json={**NEW_USER, "password": "weakpass"})
    assert response.status_code == 422
    assert "Password" in response.json()["error"]


def test_invalid_email_is_rejected(client: TestClient) -> None:
    response = client.post("/api/auth/register", json={**NEW_USER, "email": "not-an-email"})
    assert response.status_code == 422
    assert response.json()["error"].startswith("email")


def test_wrong_password_is_unauthorised(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD + "x"}
    )
    assert response.status_code == 401


def test_protected_endpoint_needs_a_token(client: TestClient) -> None:
    assert client.get("/api/categories").status_code == 401


def test_garbage_token_is_unauthorised(client: TestClient) -> None:
    response = client.get("/api/categories", headers={"Authorization": "Bearer nonsense"})
    assert response.status_code == 401
