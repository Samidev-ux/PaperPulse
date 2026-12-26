"""One HTTP wrapper for every source: timeouts, rate limiting, retries and error mapping."""

import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from http import HTTPStatus

import httpx

from server.sources.errors import SourceAuthError, SourceRequestError, SourceUnavailableError

logger = logging.getLogger(__name__)

AUTH_FAILURE_STATUSES = frozenset({HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN})
RETRYABLE_STATUSES = frozenset(
    {
        HTTPStatus.TOO_MANY_REQUESTS,
        HTTPStatus.INTERNAL_SERVER_ERROR,
        HTTPStatus.BAD_GATEWAY,
        HTTPStatus.SERVICE_UNAVAILABLE,
        HTTPStatus.GATEWAY_TIMEOUT,
    }
)
RETRY_AFTER_HEADER = "Retry-After"
MAX_RETRY_AFTER_SECONDS = 60.0
FIRST_ERROR_STATUS = 400


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int
    backoff_base_seconds: float
    min_interval_seconds: float

    def backoff_seconds(self, attempt: int) -> float:
        """Exponential backoff: base, 2 x base, 4 x base, ..."""
        return float(self.backoff_base_seconds * (2**attempt))


class HttpClient:
    """Requests with the same reliability rules for every external source."""

    def __init__(
        self,
        client: httpx.Client,
        policy: RetryPolicy,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._policy = policy
        self._sleep = sleep
        self._monotonic = monotonic
        self._last_request_at: float | None = None

    def get(
        self,
        url: str,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        return self._request(url, lambda: self._client.get(url, params=params, headers=headers))

    def post(
        self,
        url: str,
        json: object,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        return self._request(
            url, lambda: self._client.post(url, json=json, params=params, headers=headers)
        )

    def _request(self, url: str, call: Callable[[], httpx.Response]) -> httpx.Response:
        last_problem = ""
        for attempt in range(self._policy.max_retries + 1):
            is_last_attempt = attempt == self._policy.max_retries
            try:
                response = self._send(call)
            except httpx.TransportError as error:  # timeouts and connection failures
                last_problem = f"{type(error).__name__}: {error}"
                self._wait_before_retry(attempt, is_last_attempt, url, last_problem)
                continue

            status = response.status_code
            if status < FIRST_ERROR_STATUS:
                return response
            if status in AUTH_FAILURE_STATUSES:
                raise SourceAuthError(f"{url} rejected the credentials (HTTP {status}).")
            if status not in RETRYABLE_STATUSES:
                raise SourceRequestError(status, f"{url} rejected the request (HTTP {status}).")

            last_problem = f"HTTP {status}"
            delay = _retry_after_seconds(response) or self._policy.backoff_seconds(attempt)
            self._wait_before_retry(attempt, is_last_attempt, url, last_problem, delay)

        raise SourceUnavailableError(
            f"{url} still failing after {self._policy.max_retries} retries ({last_problem})."
        )

    def _send(self, call: Callable[[], httpx.Response]) -> httpx.Response:
        self._respect_min_interval()
        try:
            return call()
        finally:
            self._last_request_at = self._monotonic()

    def _respect_min_interval(self) -> None:
        if self._last_request_at is None:
            return
        elapsed = self._monotonic() - self._last_request_at
        remaining = self._policy.min_interval_seconds - elapsed
        if remaining > 0:
            self._sleep(remaining)

    def _wait_before_retry(
        self,
        attempt: int,
        is_last_attempt: bool,
        url: str,
        problem: str,
        delay: float | None = None,
    ) -> None:
        if is_last_attempt:
            return
        wait = delay if delay is not None else self._policy.backoff_seconds(attempt)
        logger.warning("%s failed (%s); retry %d in %.1fs", url, problem, attempt + 1, wait)
        self._sleep(wait)


def _retry_after_seconds(response: httpx.Response) -> float | None:
    """Read a numeric Retry-After header, capped so a bad value cannot stall a fetch."""
    raw_value = response.headers.get(RETRY_AFTER_HEADER)
    if raw_value is None:
        return None
    try:
        seconds = float(raw_value)
    except ValueError:
        return None
    return min(max(seconds, 0.0), MAX_RETRY_AFTER_SECONDS)
