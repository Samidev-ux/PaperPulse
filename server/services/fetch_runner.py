"""Runs fetches outside a request: locking, wiring, and the work that follows a fetch."""

import logging
from datetime import timedelta

import httpx
from sqlalchemy.orm import Session, sessionmaker

from server.ai.base import IAIService
from server.ai.factory import build_ai_service
from server.core.config import Settings
from server.domain.enums import FetchTrigger, SourceKind, SourceStatus
from server.notifications.factory import build_notification_service
from server.repositories.category_repository import CategoryRepository
from server.repositories.checkpoint_repository import CheckpointRepository
from server.repositories.fetch_lock_repository import FetchLockRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.citation_enricher import CitationEnricher
from server.services.citation_refresher import CitationRefresher
from server.services.fetch_service import FetchService, FetchSettings
from server.services.lock_heartbeat import LockHeartbeat
from server.services.paper_classifier import PaperClassifier
from server.services.source_health import CircuitBreakerPolicy
from server.services.summary_refresher import SummaryRefresher
from server.sources.errors import SourceError
from server.sources.http_client import RetryPolicy
from server.sources.registry import SourceRegistry

logger = logging.getLogger(__name__)


class FetchRunner:
    """Runs a complete fetch, closing every resource afterwards."""

    def __init__(self, session_factory: sessionmaker[Session], settings: Settings) -> None:
        self._session_factory = session_factory
        self._settings = settings

    def try_lock(self, trigger: FetchTrigger) -> str | None:
        """Take the fetch lock. Returns None if a fetch is already running."""
        with self._session_factory() as session:
            token = FetchLockRepository(session).acquire(trigger, self.lock_lifetime)
            if token is not None:  # nothing else is fetching, so a RUNNING log is a dead one
                FetchLogRepository(session).mark_running_as_interrupted()
            return token

    def run_if_free(self, trigger: FetchTrigger, category_ids: set[int] | None = None) -> bool:
        """Fetch unless one is already running. Returns whether this call fetched."""
        token = self.try_lock(trigger)
        if token is None:
            logger.info("Skipped the %s fetch: another fetch is running", trigger)
            return False
        self.run(trigger, token, category_ids)
        return True

    def run(
        self, trigger: FetchTrigger, lock_token: str, category_ids: set[int] | None = None
    ) -> None:
        """Run a fetch under an already taken lock, and release it afterwards."""
        try:
            with LockHeartbeat(self._session_factory, lock_token, self.lock_lifetime) as beat:
                self._run_locked(trigger, beat, category_ids)
        finally:
            with self._session_factory() as session:
                FetchLockRepository(session).release(lock_token)

    @property
    def lock_lifetime(self) -> timedelta:
        return timedelta(seconds=self._settings.fetch_lock_seconds)

    def _run_locked(
        self, trigger: FetchTrigger, beat: LockHeartbeat, category_ids: set[int] | None
    ) -> None:
        with (
            self._session_factory() as session,
            httpx.Client(
                timeout=self._settings.http_timeout_seconds, follow_redirects=True
            ) as http,
        ):
            sources = SourceRepository(session)
            registry = self._build_registry(http)
            citations = _citation_enricher(sources, registry)
            ai = build_ai_service(self._settings)
            rejected_before = _rejected_sources(sources)

            service = self._build_fetch_service(session, registry, citations, ai)
            for log in service.run(trigger, category_ids, beat.check):
                logger.info(
                    "Fetch log %d: %s, %d added, %d skipped",
                    log.id,
                    log.status,
                    log.papers_added,
                    log.papers_skipped,
                )
            self._refresh_stored_papers(session, citations, ai, beat)
            self._send_alerts(session, _rejected_sources(sources) - rejected_before)

    def _refresh_stored_papers(
        self,
        session: Session,
        citations: CitationEnricher,
        ai: IAIService,
        beat: LockHeartbeat,
    ) -> None:
        papers = PaperRepository(session)
        CitationRefresher(papers, citations).refresh(self._settings.citation_refresh_per_run)
        if self._settings.hf_api_token:
            classifier = PaperClassifier(CategoryRepository(session).list_all(), ai)
            SummaryRefresher(papers, classifier, ai).refresh(
                self._settings.summary_refresh_per_run, beat.check
            )

    def _build_fetch_service(
        self,
        session: Session,
        registry: SourceRegistry,
        citations: CitationEnricher,
        ai: IAIService,
    ) -> FetchService:
        return FetchService(
            sources=SourceRepository(session),
            categories=CategoryRepository(session),
            papers=PaperRepository(session),
            fetch_logs=FetchLogRepository(session),
            checkpoints=CheckpointRepository(session),
            paper_source_factory=registry.paper_source,
            citations=citations,
            ai=ai,
            settings=self._fetch_settings(),
        )

    def _build_registry(self, http: httpx.Client) -> SourceRegistry:
        return SourceRegistry(
            http,
            paper_policy=self._retry_policy(self._settings.http_min_interval_seconds),
            citation_policy=self._retry_policy(self._settings.http_citation_min_interval_seconds),
        )

    def _send_alerts(self, session: Session, newly_rejected: set[str]) -> None:
        notifier = build_notification_service(session, self._settings)
        for name in sorted(newly_rejected):
            notifier.notify_admins(f"{name} rejected its API key. Update it under sources.")
        notifier.notify_new_papers()
        notifier.send_pending_email()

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
            overlap_days=self._settings.fetch_overlap_days,
            breaker=CircuitBreakerPolicy(
                failure_limit=self._settings.source_failure_limit,
                pause=timedelta(hours=self._settings.source_pause_hours),
            ),
        )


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


def _rejected_sources(sources: SourceRepository) -> set[str]:
    return {
        source.name
        for source in sources.list_all()
        if source.last_status == SourceStatus.AUTH_FAILED
    }
