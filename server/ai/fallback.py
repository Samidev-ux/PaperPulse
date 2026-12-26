"""What PaperPulse does without AI."""

import re

from server.ai.base import IAIService

SUMMARY_SENTENCES = 3
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class RuleBasedFallback(IAIService):
    def summarize(self, title: str, abstract: str) -> str:
        """The opening sentences of the abstract."""
        return "\n".join(_SENTENCE_END.split(abstract.strip())[:SUMMARY_SENTENCES])

    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        """Keyword rules have already run, so there is nothing more to try."""
        return None
