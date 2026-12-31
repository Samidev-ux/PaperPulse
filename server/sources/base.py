"""Abstractions for external sources, so services never depend on a specific API."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class FetchedPaper:
    """A paper as read from a source, before it is stored."""

    external_id: str
    title: str
    abstract: str
    published_at: datetime
    url: str
    authors: list[str] = field(default_factory=list)
    category_codes: list[str] = field(default_factory=list)  # primary code first


class PaperSource(ABC):
    """A source of new papers, newest first."""

    @abstractmethod
    def fetch_page(
        self, category_codes: list[str], start: int, page_size: int
    ) -> list[FetchedPaper]:
        """Return one page of papers in any of the codes, newest submission first."""


class CitationLookup(ABC):
    """A source of citation counts."""

    @abstractmethod
    def citation_counts(self, external_ids: list[str]) -> dict[str, int]:
        """Return the counts of the papers the source knows, keyed by paper ID."""
