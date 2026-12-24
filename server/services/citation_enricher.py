"""Adds citation counts. A failure here never stops a fetch."""

import logging

from server.sources.base import CitationLookup
from server.sources.errors import SourceError

logger = logging.getLogger(__name__)

UNKNOWN_CITATIONS = 0


class CitationEnricher:
    def __init__(self, lookup: CitationLookup | None) -> None:
        self._lookup = lookup

    def citation_count(self, external_id: str) -> int:
        """Return the citation count, or 0 when it is unknown or the lookup fails."""
        if self._lookup is None:
            return UNKNOWN_CITATIONS
        try:
            count = self._lookup.citation_count(external_id)
        except SourceError as error:
            logger.warning("Citation lookup failed for %s: %s", external_id, error)
            return UNKNOWN_CITATIONS
        return count if count is not None else UNKNOWN_CITATIONS
