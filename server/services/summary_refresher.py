"""Gives AI summaries and categories to papers that only got the rule-based ones."""

from collections.abc import Callable

from server.ai.base import IAIService
from server.repositories.paper_repository import PaperRepository
from server.services.paper_classifier import PaperClassifier


class SummaryRefresher:
    def __init__(
        self, papers: PaperRepository, classifier: PaperClassifier, ai: IAIService
    ) -> None:
        self._papers = papers
        self._classifier = classifier
        self._ai = ai

    def refresh(self, limit: int, heartbeat: Callable[[], None]) -> None:
        for paper in self._papers.awaiting_ai_summary(limit):
            heartbeat()
            summary = self._ai.summarize(paper.title, paper.abstract)
            decision = None
            if summary.by_ai and paper.category_id is None:
                decision = self._classifier.decide_by_ai(paper.title, paper.abstract)
            self._papers.record_summary_attempt(paper, summary, decision)
