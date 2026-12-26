"""Looks up citation counts. A failure here never stops a fetch."""

import logging
from collections.abc import Callable

from server.sources.base import CitationLookup
from server.sources.errors import SourceAuthError, SourceError

logger = logging.getLogger(__name__)


class CitationEnricher:
    def __init__(
        self,
        lookup: CitationLookup | None,
        on_auth_failure: Callable[[], None] | None = None,
    ) -> None:
        self._lookup = lookup
        self._on_auth_failure = on_auth_failure

    def citation_counts(self, external_ids: list[str]) -> dict[str, int] | None:
        """Counts for the papers the source knows, or None if it could not be asked."""
        if self._lookup is None:
            return None
        if not external_ids:
            return {}
        try:
            return self._lookup.citation_counts(external_ids)
        except SourceAuthError as error:
            logger.error("Citation source rejected the credentials: %s", error)
            self._lookup = None  # stop calling it for the rest of this run
            if self._on_auth_failure:
                self._on_auth_failure()
        except SourceError as error:
            logger.warning("Citation lookup of %d papers failed: %s", len(external_ids), error)
        return None
