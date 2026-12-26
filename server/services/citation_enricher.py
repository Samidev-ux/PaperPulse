"""Adds citation counts. A failure here never stops a fetch."""

import logging
from collections.abc import Callable

from server.sources.base import CitationLookup
from server.sources.errors import SourceAuthError, SourceError

logger = logging.getLogger(__name__)

UNKNOWN_CITATIONS = 0


class CitationEnricher:
    def __init__(
        self,
        lookup: CitationLookup | None,
        on_auth_failure: Callable[[], None] | None = None,
    ) -> None:
        self._lookup = lookup
        self._on_auth_failure = on_auth_failure

    @property
    def is_available(self) -> bool:
        return self._lookup is not None

    def citation_count(self, external_id: str) -> int:
        """Return the citation count, or 0 when it is unknown or the lookup fails."""
        if self._lookup is None:
            return UNKNOWN_CITATIONS
        try:
            count = self._lookup.citation_count(external_id)
        except SourceAuthError as error:
            logger.error("Citation source rejected the credentials: %s", error)
            self._lookup = None  # stop calling it for the rest of this run
            if self._on_auth_failure:
                self._on_auth_failure()
            return UNKNOWN_CITATIONS
        except SourceError as error:
            logger.warning("Citation lookup failed for %s: %s", external_id, error)
            return UNKNOWN_CITATIONS
        return count if count is not None else UNKNOWN_CITATIONS
