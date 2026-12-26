from fastapi.testclient import TestClient

URL = "/api/notifications/preferences"


def test_preferences_are_saved_per_user(
    client: TestClient, user_headers: dict[str, str], admin_headers: dict[str, str]
) -> None:
    body = {"categoryIds": [1], "keywords": [" RAG ", "rag"], "emailEnabled": False}
    saved = client.put(URL, json=body, headers=user_headers).json()

    assert saved == {"categoryIds": [1], "keywords": ["RAG"], "emailEnabled": False}
    assert client.get(URL, headers=admin_headers).json()["keywords"] == []


def test_unknown_category_is_rejected(client: TestClient, user_headers: dict[str, str]) -> None:
    response = client.put(URL, json={"categoryIds": [99]}, headers=user_headers)
    assert response.status_code == 422


def test_new_user_has_no_notifications(client: TestClient, user_headers: dict[str, str]) -> None:
    assert client.get("/api/notifications", headers=user_headers).json()["total"] == 0
