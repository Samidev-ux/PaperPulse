"""Wires a FetchService with its own session and HTTP client, for background runs."""

import logging
from datetime import timedelta

import httpx
from sqlalchemy.orm import Session, sessionmaker

from server.ai.factory import build_ai_service
from server.core.config import Settings
from server.domain.enums import FetchTrigger, SourceKind, SourceStatus
from server.notifications.channels import ConsoleChannel, EmailChannel
from server.repositories.category_repository import CategoryRepository
from server.repositories.checkpoint_repository import CheckpointRepository
from server.repositories.fetch_lock_repository import FetchLockRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.notification_repository import NotificationRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.repositories.user_repository import UserRepository
from server.services.citation_enricher import CitationEnricher
from server.services.fetch_service import FetchService, FetchSettings
from server.services.notification_service import NotificationService
from server.sources.errors import SourceError, SourceUnavailableError
from server.sources.http_client import RetryPolicy
from server.sources.registry import SourceRegistry

logger = logging.getLogger(__name__)


class FetchRunner:
    """Runs a complete fetch outside a request, closing every resource afterwards."""

    def __init__(self, session_factory: sessionmaker[Session], settings: Settings) -> None:
        self._session_factory = session_factory
        self._settings = settings

    def try_lock(self, trigger: FetchTrigger) -> str | None:
        """Take the fetch lock. Returns None if a fetch is already running."""
        with self._session_factory() as session:
            return FetchLockRepository(session).acquire(trigger, self._lock_lifetime())

    def run_if_free(self, trigger: FetchTrigger, category_ids: set[int] | None = None) -> None:
        token = self.try_lock(trigger)
        if token is None:
            logger.info("Skipped the %s fetch: another fetch is running", trigger)
            return
        self.run(trigger, token, category_ids)

    def run(
        self, trigger: FetchTrigger, lock_token: str, category_ids: set[int] | None = None
    ) -> None:
        """Run a fetch under an already taken lock, and release it afterwards."""
        try:
            self._run(trigger, lock_token, category_ids)
        finally:
            with self._session_factory() as session:
                FetchLockRepository(session).release(lock_token)

    def recover(self) -> None:
        """Clean up after a server that stopped mid-fetch.

        shortcut: assumes one server process; with several, rely on the lock expiry instead.
        """
        with self._session_factory() as session:
            FetchLockRepository(session).force_release()
            FetchLogRepository(session).mark_running_as_interrupted()

    def _run(self, trigger: FetchTrigger, lock_token: str, category_ids: set[int] | None) -> None:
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
            lock = FetchLockRepository(session)

            def keep_lock() -> None:
                if not lock.renew(lock_token, self._lock_lifetime()):
                    raise SourceUnavailableError("The fetch lock was taken over.")

            service = FetchService(
                sources=sources,
                categories=CategoryRepository(session),
                papers=PaperRepository(session),
                fetch_logs=FetchLogRepository(session),
                checkpoints=CheckpointRepository(session),
                paper_source_factory=registry.paper_source,
                citations=self._citation_enricher(sources, registry),
                ai=build_ai_service(self._settings),
                settings=self._fetch_settings(),
            )
            rejected_before = _rejected_sources(sources)
            for log in service.run(trigger, category_ids, keep_lock):
                logger.info(
                    "Fetch log %d: %s, %d added, %d skipped",
                    log.id,
                    log.status,
                    log.papers_added,
                    log.papers_skipped,
                )
            self._send_alerts(session, _rejected_sources(sources) - rejected_before)

    def _send_alerts(self, session: Session, newly_rejected: set[str]) -> None:
        notifier = NotificationService(
            notifications=NotificationRepository(session),
            users=UserRepository(session),
            console=ConsoleChannel(),
            email=EmailChannel(
                self._settings.smtp_host,
                self._settings.smtp_port,
                self._settings.smtp_sender,
                self._settings.smtp_timeout_seconds,
            ),
        )
        for name in sorted(newly_rejected):
            notifier.notify_admins(f"{name} rejected its API key. Update it under sources.")
        notifier.notify_new_papers()
        notifier.send_pending_email()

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

    def _lock_lifetime(self) -> timedelta:
        return timedelta(minutes=self._settings.fetch_lock_minutes)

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
            source_failure_limit=self._settings.source_failure_limit,
            source_pause_hours=self._settings.source_pause_hours,
        )


def _rejected_sources(sources: SourceRepository) -> set[str]:
    return {
        source.name
        for source in sources.list_all()
        if source.last_status == SourceStatus.AUTH_FAILED
    }
