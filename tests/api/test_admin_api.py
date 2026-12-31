from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.domain.enums import FetchTrigger


def test_user_cannot_call_admin_endpoints(client: TestClient, user_headers: dict[str, str]) -> None:
    assert client.get("/api/admin/sources", headers=user_headers).status_code == 403


def test_admin_lists_sources_with_masked_keys(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    client.put("/api/admin/sources/2", json={"apiKey": "secret-key-1234"}, headers=admin_headers)
    sources = client.get("/api/admin/sources", headers=admin_headers).json()["items"]

    assert [source["name"] for source in sources] == ["arXiv", "Semantic Scholar"]
    assert sources[1]["apiKey"] == "****1234"


def test_admin_can_deactivate_a_source(client: TestClient, admin_headers: dict[str, str]) -> None:
    response = client.put("/api/admin/sources/1", json={"isActive": False}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["isActive"] is False


def test_invalid_base_url_is_rejected(client: TestClient, admin_headers: dict[str, str]) -> None:
    response = client.put(
        "/api/admin/sources/1", json={"baseUrl": "ftp://x"}, headers=admin_headers
    )
    assert response.status_code == 422


def test_unknown_source_is_not_found(client: TestClient, admin_headers: dict[str, str]) -> None:
    assert client.get("/api/admin/sources/99", headers=admin_headers).status_code == 404


def test_admin_adds_a_category(client: TestClient, admin_headers: dict[str, str]) -> None:
    body = {"name": "Security", "sourceCodes": ["cs.CR"], "keywords": ["malware", "malware"]}
    response = client.post("/api/admin/categories", json=body, headers=admin_headers)

    assert response.status_code == 201
    assert response.json()["keywords"] == ["malware"]


def test_duplicate_category_is_a_conflict(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    body = {"name": "nlp", "sourceCodes": ["cs.CL"]}
    response = client.post("/api/admin/categories", json=body, headers=admin_headers)
    assert response.status_code == 409


def test_invalid_category_code_is_rejected(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    body = {"name": "Bad", "sourceCodes": ["CS CL!"]}
    response = client.post("/api/admin/categories", json=body, headers=admin_headers)
    assert response.status_code == 422


def test_fetch_now_is_accepted_and_logged(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    response = client.post("/api/admin/fetch", headers=admin_headers)
    assert response.status_code == 202

    logs = client.get("/api/admin/fetch-logs", headers=admin_headers).json()["items"]
    assert len(logs) == 1
    assert logs[0]["trigger"] == "ADMIN"
    assert logs[0]["startedAt"].endswith("+00:00")


def test_fetch_now_conflicts_while_a_fetch_is_running(
    app: FastAPI, client: TestClient, admin_headers: dict[str, str]
) -> None:
    assert app.state.context.fetch_runner.try_lock(FetchTrigger.SCHEDULER)
    assert client.post("/api/admin/fetch", headers=admin_headers).status_code == 409


def test_new_category_is_backfilled(client: TestClient, admin_headers: dict[str, str]) -> None:
    body = {"name": "Security", "sourceCodes": ["cs.CR"]}
    client.post("/api/admin/categories", json=body, headers=admin_headers)

    assert client.get("/api/admin/fetch-logs", headers=admin_headers).json()["total"] == 1
