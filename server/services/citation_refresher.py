"""Keeps stored citation counts up to date."""

from server.repositories.paper_repository import PaperRepository
from server.services.citation_enricher import CitationEnricher


class CitationRefresher:
    def __init__(self, papers: PaperRepository, citations: CitationEnricher) -> None:
        self._papers = papers
        self._citations = citations

    def refresh(self, limit: int) -> None:
        """Look up the `limit` papers whose counts were checked longest ago."""
        papers = self._papers.least_recently_cited(limit)
        counts = self._citations.citation_counts([paper.external_id for paper in papers])
        if counts is not None:
            self._papers.set_citations(papers, counts)
