"""The console menus, driven by typed answers, against the real API."""

import builtins
import getpass
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from client.api_client import ApiClient
from client.menus.home_menu import HomeMenu
from scripts.seed_demo import seed_demo_papers
from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, USER_EMAIL, USER_PASSWORD


class InProcessHttp:
    """Stands in for requests.Session, sending calls to the app under test."""

    def __init__(self, client: TestClient) -> None:
        self._client = client

    def request(self, method: str, url: str, *, timeout: float, **options: Any) -> Any:
        response = self._client.request(method, url, **options)
        response.reason = response.reason_phrase  # type: ignore[attr-defined]
        return response


def run_client(client: TestClient, monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    typed: Iterator[str] = iter(answers)
    monkeypatch.setattr(builtins, "input", lambda _label="": next(typed))
    monkeypatch.setattr(getpass, "getpass", lambda _label="": next(typed))
    api = ApiClient("")
    api._http = InProcessHttp(client)  # type: ignore[assignment]
    HomeMenu(api).run()
    assert next(typed, None) is None, "not every answer was used"


def test_user_menus(
    client: TestClient,
    seeded: Session,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    seed_demo_papers(seeded)
    search = ["4", "agents", "n", "n", ""]
    # open, like, rate, save, start reading, show, then undo all three, back
    open_first = ["1", "2", "5", "5", "good", "7", "8", "2", "1", "4", "6", "9", "10", ""]
    browse = ["1", "", "", "2", "2000-01-01", "2999-01-01", "4", "n", "p", "", "3", "1", "", ""]
    bad_input = ["2", "not-a-date", "4", ""]
    lists = ["5", "0", "", "6", "8", "1", "RAG", "y", "7", "9"]
    login = ["1", USER_EMAIL, USER_PASSWORD]

    answers = [*login, *search, *open_first, *browse, *bad_input, *lists, "3"]
    run_client(client, monkeypatch, answers)

    shown = capsys.readouterr().out
    for expected in [
        "Rating saved.",
        "Added to your reading list.",
        "Reaction removed.",
        "Rating removed.",
        "Removed from your reading list.",
        "Alert settings saved.",
    ]:
        assert expected in shown
    assert "Please enter dates as YYYY-MM-DD." in shown


def test_sign_up_checks_input_before_calling_the_server(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    weak = ["2", "someone", "someone@example.com", "weak"]
    good = ["2", "someone", "someone@example.com", "Strong@123", "Strong@123"]

    run_client(client, monkeypatch, [*weak, *good, "3"])

    shown = capsys.readouterr().out
    assert "Password must be at least" in shown
    assert "Registration successful" in shown


def test_admin_menus(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sources = ["1", "2", "1", "3", "1", "", "", "n"]
    category = ["4", "Security", "cs.CR", "malware"]
    rest = ["5", "6", "7", "8"]
    login = ["1", ADMIN_EMAIL, ADMIN_PASSWORD]

    run_client(client, monkeypatch, [*login, *sources, *category, *rest, "3"])

    shown = capsys.readouterr().out
    assert "Source updated." in shown
    assert "Category 'Security' added." in shown
