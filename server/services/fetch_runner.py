"""Wires a FetchService with its own session and HTTP client, for background runs."""

import logging

import httpx
from sqlalchemy.orm import Session, sessionmaker

from server.core.config import Settings
from server.domain.enums import FetchTrigger, SourceKind, SourceStatus
from server.repositories.category_repository import CategoryRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.citation_enricher import CitationEnricher
from server.services.fetch_service import FetchService, FetchSettings
from server.sources.errors import SourceError
from server.sources.http_client import RetryPolicy
from server.sources.registry import SourceRegistry

logger = logging.getLogger(__name__)


class FetchRunner:
    """Runs a complete fetch outside a request, closing every resource afterwards."""

    def __init__(self, session_factory: sessionmaker[Session], settings: Settings) -> None:
        self._session_factory = session_factory
        self._settings = settings

    def run(self, trigger: FetchTrigger) -> None:
        with (
            self._session_factory() as session,
            httpx.Client(
                timeout=self._settings.http_timeout_seconds, follow_redirects=True
            ) as raw_client,
        ):
            registry = SourceRegistry(
                raw_client,
                paper_policy=self._retry_policy(self._settings.http_min_interval_seconds),
                citation_policy=self._retry_policy(
                    self._settings.http_citation_min_interval_seconds
                ),
            )
            sources = SourceRepository(session)
            service = FetchService(
                sources=sources,
                categories=CategoryRepository(session),
                papers=PaperRepository(session),
                fetch_logs=FetchLogRepository(session),
                paper_source_factory=registry.paper_source,
                citations=self._citation_enricher(sources, registry),
                settings=self._fetch_settings(),
            )
            for log in service.run(trigger):
                logger.info(
                    "Fetch log %d: %s, %d added, %d skipped",
                    log.id,
                    log.status,
                    log.papers_added,
                    log.papers_skipped,
                )

    @staticmethod
    def _citation_enricher(sources: SourceRepository, registry: SourceRegistry) -> CitationEnricher:
        active = sources.list_active(SourceKind.CITATIONS)
        if not active:
            return CitationEnricher(None)
        source = active[0]
        try:
            lookup = registry.citation_lookup(source)
        except SourceError as error:
            logger.warning("Citations disabled for this run: %s", error)
            return CitationEnricher(None)

        def mark_auth_failed() -> None:
            source.last_status = SourceStatus.AUTH_FAILED
            sources.save(source)

        return CitationEnricher(lookup, on_auth_failure=mark_auth_failed)

    def _retry_policy(self, min_interval_seconds: float) -> RetryPolicy:
        return RetryPolicy(
            max_retries=self._settings.http_max_retries,
            backoff_base_seconds=self._settings.http_backoff_base_seconds,
            min_interval_seconds=min_interval_seconds,
        )

    def _fetch_settings(self) -> FetchSettings:
        return FetchSettings(
            page_size=self._settings.fetch_page_size,
            max_pages_per_category=self._settings.fetch_max_pages_per_category,
            default_lookback_days=self._settings.fetch_default_lookback_days,
        )
