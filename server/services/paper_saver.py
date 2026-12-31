"""Turns fetched papers into stored ones: category, citations and summary."""

from dataclasses import dataclass

from server.ai.base import IAIService
from server.core.clock import utc_now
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
        unseen = {
            fetched.external_id: fetched
            for fetched in page
            if not self._papers.exists(fetched.external_id)
        }
        # Lookups are slow, so build every paper before staging any of them.
        counts = self._citations.citation_counts(list(unseen))
        new_papers = [
            self._build(source_id, classifier, fetched, counts) for fetched in unseen.values()
        ]
        for paper in new_papers:
            self._papers.add(paper)
        return SaveResult(added=len(new_papers), skipped=len(page) - len(new_papers))

    def _build(
        self,
        source_id: int,
        classifier: PaperClassifier,
        fetched: FetchedPaper,
        counts: dict[str, int] | None,
    ) -> Paper:
        decision = classifier.decide(fetched)
        summary = self._ai.summarize(fetched.title, fetched.abstract)
        return Paper(
            external_id=fetched.external_id,
            source_id=source_id,
            title=fetched.title,
            abstract=fetched.abstract,
            authors=fetched.authors,
            published_at=fetched.published_at,
            category_id=decision.category_id,
            category_method=decision.method,
            citation_count=(counts or {}).get(fetched.external_id, 0),
            citations_checked_at=None if counts is None else utc_now(),
            paper_url=fetched.url,
            ai_summary=summary.text,
            summary_by_ai=summary.by_ai,
        )
