"""Every API error case from the implementation plan, against a fake transport."""

from collections.abc import Iterator

import httpx
import pytest

from server.sources.errors import SourceAuthError, SourceRequestError, SourceUnavailableError
from server.sources.http_client import HttpClient, RetryPolicy

URL = "https://source.test/api"
POLICY = RetryPolicy(max_retries=3, backoff_base_seconds=2.0, min_interval_seconds=0.0)


class Recorder:
    """Replays scripted responses and records every sleep the client asks for."""

    def __init__(self, outcomes: list[httpx.Response | Exception]) -> None:
        self._outcomes: Iterator[httpx.Response | Exception] = iter(outcomes)
        self.calls = 0
        self.sleeps: list[float] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        outcome = next(self._outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def client(self) -> HttpClient:
        raw = httpx.Client(transport=httpx.MockTransport(self.handle))
        return HttpClient(raw, POLICY, sleep=self.sleeps.append)


def test_success_needs_no_retry() -> None:
    recorder = Recorder([httpx.Response(200, text="ok")])
    assert recorder.client().get(URL).text == "ok"
    assert recorder.calls == 1


def test_server_errors_are_retried_with_exponential_backoff() -> None:
    recorder = Recorder([httpx.Response(503), httpx.Response(500), httpx.Response(200)])
    assert recorder.client().get(URL).status_code == 200
    assert recorder.sleeps == [2.0, 4.0]


def test_rate_limit_waits_for_retry_after() -> None:
    recorder = Recorder([httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200)])
    recorder.client().get(URL)
    assert recorder.sleeps == [7.0]


def test_timeouts_are_retried() -> None:
    recorder = Recorder([httpx.ReadTimeout("slow"), httpx.Response(200)])
    assert recorder.client().get(URL).status_code == 200
    assert recorder.calls == 2


def test_gives_up_after_max_retries() -> None:
    recorder = Recorder([httpx.Response(502)] * 4)
    with pytest.raises(SourceUnavailableError):
        recorder.client().get(URL)
    assert recorder.calls == 4


@pytest.mark.parametrize("status", [401, 403])
def test_auth_failures_are_not_retried(status: int) -> None:
    recorder = Recorder([httpx.Response(status)])
    with pytest.raises(SourceAuthError):
        recorder.client().get(URL)
    assert recorder.calls == 1


@pytest.mark.parametrize("status", [400, 404])
def test_client_errors_are_not_retried(status: int) -> None:
    recorder = Recorder([httpx.Response(status)])
    with pytest.raises(SourceRequestError) as raised:
        recorder.client().get(URL)
    assert raised.value.status_code == status
    assert recorder.calls == 1


def test_requests_are_spaced_by_the_minimum_interval() -> None:
    sleeps: list[float] = []
    ticks = iter([0.0, 1.0, 1.0])  # first request ends at 0s, second starts at 1s
    raw = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200)))
    spaced = RetryPolicy(max_retries=0, backoff_base_seconds=1.0, min_interval_seconds=3.0)
    http = HttpClient(raw, spaced, sleep=sleeps.append, monotonic=lambda: next(ticks))
    http.get(URL)
    http.get(URL)
    assert sleeps == [3.0 - 1.0]
