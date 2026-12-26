"""The plan's main flows, end to end through the API against local fakes."""

import re
import threading
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.domain.enums import FetchTrigger
from tests.conftest import login
from tests.system.fakes import FakeApis, MailSink

Headers = dict[str, str]


def fetch(client: TestClient, headers: Headers) -> dict[str, Any]:
    """Press "Fetch now" and return the resulting log."""
    assert client.post("/api/admin/fetch", headers=headers).status_code == 202
    log: dict[str, Any] = get(client, headers, "/api/admin/fetch-logs")["items"][0]
    return log


def get(client: TestClient, headers: Headers, url: str) -> Any:
    response = client.get(url, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_sign_up_browse_rate_save_and_track(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.papers = [("1", "Language agents", "cs.CL")]
    fetch(client, admin_headers)
    account = {"username": "newbie", "email": "new@example.com", "password": "Strong@123"}
    assert client.post("/api/auth/register", json=account).status_code == 201
    me = login(client, account["email"], account["password"])

    [paper] = get(client, me, "/api/papers")["items"]
    paper_url = f"/api/papers/{paper['paperId']}"
    client.put(f"{paper_url}/rating", json={"stars": 4}, headers=me)
    client.post("/api/reading-list", json={"paperId": paper["paperId"]}, headers=me)
    status = {"status": "READING"}
    client.patch(f"/api/reading-list/{paper['paperId']}", json=status, headers=me)

    detail = get(client, me, paper_url)
    assert (detail["myStars"], detail["readingStatus"]) == (4, "READING")
    assert detail["citationCount"] == 3


def test_new_category_is_filled_by_its_backfill(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.papers = [("7", "Malware detection", "cs.CR")]
    body = {"name": "Security", "sourceCodes": ["cs.CR"]}
    category = client.post("/api/admin/categories", json=body, headers=admin_headers).json()

    found = get(client, admin_headers, f"/api/papers?categoryId={category['categoryId']}")
    assert found["total"] == 1


def test_interrupted_fetch_completes_after_a_restart(
    app: FastAPI, client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.papers = [(str(number), f"Paper {number}", "cs.CL") for number in range(5)]
    apis.failure = lambda start: 500 if start > 0 else None
    assert fetch(client, admin_headers)["status"] == "FAILED"

    apis.failure = lambda _start: None
    assert app.state.context.fetch_runner.run_if_free(FetchTrigger.STARTUP)

    assert get(client, admin_headers, "/api/papers")["total"] == 5


def test_second_fetch_is_refused_while_one_runs(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    reached, release = threading.Event(), threading.Event()

    def hold() -> None:
        reached.set()
        release.wait(timeout=30)

    apis.before_reply = hold
    first = threading.Thread(
        target=client.post, args=["/api/admin/fetch"], kwargs={"headers": admin_headers}
    )
    first.start()
    assert reached.wait(timeout=30)
    try:
        second = client.post("/api/admin/fetch", headers=admin_headers)
    finally:
        release.set()
        first.join(timeout=60)

    assert second.status_code == 409


def test_fetch_succeeds_after_a_rate_limit(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.papers = [("1", "Language agents", "cs.CL")]
    answers = iter([429])
    apis.failure = lambda _start: next(answers, None)

    log = fetch(client, admin_headers)
    assert (log["status"], log["papersAdded"]) == ("SUCCEEDED", 1)


def test_rejected_key_marks_the_source_and_alerts_the_admin(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.failure = lambda _start: 401
    fetch(client, admin_headers)

    arxiv = get(client, admin_headers, "/api/admin/sources/1")
    [alert] = get(client, admin_headers, "/api/notifications")["items"]
    assert arxiv["lastStatus"] == "AUTH_FAILED"
    assert "arXiv" in alert["message"]


def test_keyword_match_is_shown_and_emailed(
    client: TestClient,
    admin_headers: Headers,
    user_headers: Headers,
    apis: FakeApis,
    mail: MailSink,
) -> None:
    client.put(
        "/api/notifications/preferences", json={"keywords": ["agents"]}, headers=user_headers
    )
    apis.papers = [("1", "Language agents", "cs.CL")]
    fetch(client, admin_headers)

    assert get(client, user_headers, "/api/notifications")["total"] == 1
    [message] = mail.messages
    assert "Language agents" in message


def test_without_ai_the_summary_is_the_opening_of_the_abstract(
    client: TestClient, admin_headers: Headers, apis: FakeApis
) -> None:
    apis.papers = [("1", "Language agents", "cs.CL")]
    fetch(client, admin_headers)

    [paper] = get(client, admin_headers, "/api/papers")["items"]
    detail = get(client, admin_headers, f"/api/papers/{paper['paperId']}")
    assert detail["summary"] == "First.\nSecond.\nThird."


def test_email_alerts_start_after_the_address_is_verified(
    client: TestClient, admin_headers: Headers, apis: FakeApis, mail: MailSink
) -> None:
    account = {"username": "newbie", "email": "new@example.com", "password": "Strong@123"}
    client.post("/api/auth/register", json=account)
    me = login(client, account["email"], account["password"])
    client.put("/api/notifications/preferences", json={"keywords": ["agents"]}, headers=me)

    apis.papers = [("1", "Language agents", "cs.CL")]
    fetch(client, admin_headers)
    [alert] = get(client, me, "/api/notifications")["items"]
    assert (mail.messages, alert["isRead"]) == ([], False)

    assert client.post("/api/auth/email/code", headers=me).status_code == 200
    assert client.post("/api/auth/email/code", headers=me).status_code == 409
    code = re.search(r"code is (\d{6})", mail.messages[0])
    assert code
    wrong = client.post("/api/auth/email/verify", json={"code": "x"}, headers=me)
    assert wrong.status_code == 422
    client.post("/api/auth/email/verify", json={"code": code.group(1)}, headers=me)
    assert get(client, me, "/api/notifications/preferences")["emailVerified"] is True

    client.post(
        "/api/notifications/read",
        json={"notificationIds": [alert["notificationId"]]},
        headers=me,
    )
    assert get(client, me, "/api/notifications")["items"][0]["isRead"] is True
    apis.papers.insert(0, ("2", "More agents", "cs.CL"))
    fetch(client, admin_headers)
    assert "More agents" in mail.messages[-1]
