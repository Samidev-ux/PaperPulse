"""Looks up citation counts again for papers that still have none."""

from collections.abc import Callable

from server.repositories.paper_repository import PaperRepository
from server.services.citation_enricher import CitationEnricher


class CitationRefresher:
    def __init__(self, papers: PaperRepository, citations: CitationEnricher) -> None:
        self._papers = papers
        self._citations = citations

    def refresh(self, limit: int, heartbeat: Callable[[], None]) -> None:
        """Check up to `limit` uncited papers, those waiting longest first."""
        for paper in self._papers.uncited(limit):
            heartbeat()
            self._papers.set_citations(paper, self._citations.citation_count(paper.external_id))
