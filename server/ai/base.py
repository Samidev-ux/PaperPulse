"""The two jobs AI does in PaperPulse, independent of any provider."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


class AIError(Exception):
    """The AI provider failed or answered with something unusable."""


@dataclass(frozen=True)
class Summary:
    text: str
    by_ai: bool  # False: the rule-based stand-in, to be redone when AI is available


class IAIService(ABC):
    @abstractmethod
    def summarize(self, title: str, abstract: str) -> Summary:
        """Return three short lines: problem, approach and result."""

    @abstractmethod
    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        """Pick one of `categories`, or None if none can be chosen."""
