"""Turns fetched papers into stored ones: category, citations and summary."""

from dataclasses import dataclass

from server.ai.base import IAIService
from server.models import Paper
from server.repositories.paper_repository import PaperRepository
from server.services.citation_enricher import CitationEnricher
from server.services.paper_classifier import PaperClassifier
from server.sources.base import FetchedPaper


@dataclass(frozen=True)
class SaveResult:
    added: int
    skipped: int


class PaperSaver:
    def __init__(
        self, papers: PaperRepository, citations: CitationEnricher, ai: IAIService
    ) -> None:
        self._papers = papers
        self._citations = citations
        self._ai = ai

    def stage_new(
        self, source_id: int, classifier: PaperClassifier, page: list[FetchedPaper]
    ) -> SaveResult:
        """Stage the unseen papers of a page. The caller commits them with its checkpoint."""
        # Lookups are slow, so build every paper before staging any of them.
        new_papers: dict[str, Paper] = {}
        for fetched in page:
            if fetched.external_id not in new_papers and not self._papers.exists(
                fetched.external_id
            ):
                new_papers[fetched.external_id] = self._build(source_id, classifier, fetched)
        for paper in new_papers.values():
            self._papers.add(paper)
        return SaveResult(added=len(new_papers), skipped=len(page) - len(new_papers))

    def _build(self, source_id: int, classifier: PaperClassifier, fetched: FetchedPaper) -> Paper:
        decision = classifier.decide(fetched)
        return Paper(
            external_id=fetched.external_id,
            source_id=source_id,
            title=fetched.title,
            abstract=fetched.abstract,
            authors=fetched.authors,
            published_at=fetched.published_at,
            category_id=decision.category_id,
            category_method=decision.method,
            citation_count=self._citations.citation_count(fetched.external_id),
            paper_url=fetched.url,
            ai_summary=self._ai.summarize(fetched.title, fetched.abstract),
        )
