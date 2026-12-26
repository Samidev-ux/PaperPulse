"""The two jobs AI does in PaperPulse, independent of any provider."""

from abc import ABC, abstractmethod


class AIError(Exception):
    """The AI provider failed or answered with something unusable."""


class IAIService(ABC):
    @abstractmethod
    def summarize(self, title: str, abstract: str) -> str:
        """Return three short lines: problem, approach and result."""

    @abstractmethod
    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        """Pick one of `categories`, or None if none can be chosen."""
