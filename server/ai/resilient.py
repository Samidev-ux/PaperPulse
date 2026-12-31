"""Uses the AI provider when it can, and the fallback when it cannot."""

import logging
from collections.abc import Callable

from server.ai.base import AIError, IAIService, Summary

logger = logging.getLogger(__name__)


class ResilientAIService(IAIService):
    """Never raises. Stops calling a provider that keeps failing or has used its budget."""

    def __init__(
        self, primary: IAIService, fallback: IAIService, failure_limit: int, call_limit: int
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._failure_limit = failure_limit
        self._calls_left = call_limit
        self._failures_in_a_row = 0

    def summarize(self, title: str, abstract: str) -> Summary:
        return self._attempt(
            lambda: self._primary.summarize(title, abstract),
            lambda: self._fallback.summarize(title, abstract),
        )

    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        return self._attempt(
            lambda: self._primary.choose_category(title, abstract, categories),
            lambda: self._fallback.choose_category(title, abstract, categories),
        )

    def _attempt[T](self, ask: Callable[[], T], otherwise: Callable[[], T]) -> T:
        if self._calls_left <= 0 or self._failures_in_a_row >= self._failure_limit:
            return otherwise()
        self._calls_left -= 1
        try:
            answer = ask()
        except AIError as error:
            self._failures_in_a_row += 1
            logger.warning("Using the fallback: %s", error)
            return otherwise()
        self._failures_in_a_row = 0
        return answer
