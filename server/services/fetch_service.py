"""Fetches new papers from every active paper source and stores them."""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from server.ai.base import IAIService
from server.core.clock import as_utc, utc_now
from server.domain.enums import (
    CheckpointStatus,
    FetchStatus,
    FetchTrigger,
    SourceKind,
    SourceStatus,
)
from server.models import Category, FetchCheckpoint, FetchLog, Paper, Source
from server.repositories.category_repository import CategoryRepository
from server.repositories.checkpoint_repository import CheckpointRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.citation_enricher import CitationEnricher
from server.services.paper_classifier import PaperClassifier
from server.sources.base import FetchedPaper, PaperSource
from server.sources.errors import (
    SourceAuthError,
    SourceError,
    SourceParseError,
    SourceRequestError,
)
from server.sources.registry import PaperSourceFactory

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FetchSettings:
    page_size: int
    max_pages_per_category: int
    default_lookback_days: int
    overlap_days: int = 4
    source_failure_limit: int = 5
    source_pause_hours: int = 6


@dataclass
class _SourceRun:
    """The state of one source's fetch, shared by the steps of that fetch."""

    source: Source
    paper_source: PaperSource
    classifier: PaperClassifier
    heartbeat: Callable[[], None]
    added: int = 0
    skipped: int = 0
    problems: list[str] = field(default_factory=list)


class FetchService:
    """Runs one fetch: every active paper source, category by category, newest papers first."""

    def __init__(
        self,
        *,
        sources: SourceRepository,
        categories: CategoryRepository,
        papers: PaperRepository,
        fetch_logs: FetchLogRepository,
        checkpoints: CheckpointRepository,
        paper_source_factory: PaperSourceFactory,
        citations: CitationEnricher,
        ai: IAIService,
        settings: FetchSettings,
    ) -> None:
        self._sources = sources
        self._categories = categories
        self._papers = papers
        self._fetch_logs = fetch_logs
        self._checkpoints = checkpoints
        self._paper_source_factory = paper_source_factory
        self._citations = citations
        self._ai = ai
        self._settings = settings

    def run(
        self,
        trigger: FetchTrigger,
        category_ids: set[int] | None = None,
        heartbeat: Callable[[], None] = lambda: None,
    ) -> list[FetchLog]:
        """Fetch all categories, or only `category_ids`. `heartbeat` is called before each page."""
        categories = self._categories.list_all()
        classifier = PaperClassifier(categories, self._ai)
        wanted = [
            category
            for category in categories
            if category.source_codes and (category_ids is None or category.id in category_ids)
        ]
        return [
            self._fetch_source(source, wanted, classifier, heartbeat, trigger)
            for source in self._sources.list_active(SourceKind.PAPERS)
        ]

    def _fetch_source(
        self,
        source: Source,
        categories: list[Category],
        classifier: PaperClassifier,
        heartbeat: Callable[[], None],
        trigger: FetchTrigger,
    ) -> FetchLog:
        log = self._fetch_logs.start(source.id, trigger)
        logger.info("Fetching %s", source.name)

        try:
            paper_source = self._paper_source_factory(source)
        except SourceError as error:
            return self._finish(source, log, SourceStatus.FAILED, error_message=str(error))

        run = _SourceRun(source, paper_source, classifier, heartbeat)
        message: str | None = None
        try:
            for category in categories:
                self._fetch_category(run, category)
        except SourceAuthError as error:
            status, message = SourceStatus.AUTH_FAILED, str(error)
        except SourceError as error:
            status, message = SourceStatus.FAILED, str(error)
        else:
            # A skipped request fails the run, so the window stays put and it is retried.
            status = SourceStatus.FAILED if run.problems else SourceStatus.OK
            message = "; ".join(run.problems[:3]) or None
        return self._finish(source, log, status, run=run, error_message=message)

    def _fetch_category(self, run: _SourceRun, category: Category) -> None:
        """Read pages from the checkpoint until papers get older than the window.

        If the page limit is reached first, the next run carries on from the saved offset.
        """
        checkpoint = self._checkpoints.get_or_create(run.source.id, category.id)
        if checkpoint.next_start_offset == 0:
            checkpoint.run_started_at = utc_now()
            checkpoint.status = CheckpointStatus.IN_PROGRESS
        window_start = self._window_start(checkpoint)
        page_size = self._settings.page_size

        for _ in range(self._settings.max_pages_per_category):
            run.heartbeat()
            try:
                batch = run.paper_source.fetch_page(
                    category.source_codes, checkpoint.next_start_offset, page_size
                )
            except SourceRequestError as error:  # 400/404: skip this category
                run.problems.append(str(error))
                self._close(checkpoint, CheckpointStatus.INCOMPLETE)
                return
            except SourceParseError as error:  # unreadable page: skip it, read the next
                run.problems.append(str(error))
                checkpoint.status = CheckpointStatus.INCOMPLETE
                checkpoint.next_start_offset += page_size
                self._checkpoints.commit()
                continue

            in_window = [paper for paper in batch if paper.published_at >= window_start]
            self._save_page(run, in_window)
            checkpoint.next_start_offset += page_size
            if len(in_window) < len(batch) or len(batch) < page_size:
                self._close(checkpoint, checkpoint.status)
                return
            self._checkpoints.commit()

        if checkpoint.status == CheckpointStatus.INCOMPLETE:
            self._close(checkpoint, CheckpointStatus.INCOMPLETE)

    def _close(self, checkpoint: FetchCheckpoint, status: CheckpointStatus) -> None:
        """End a category's pass. The window moves only if nothing was skipped."""
        if status == CheckpointStatus.IN_PROGRESS:
            checkpoint.last_successful_at = checkpoint.run_started_at
            status = CheckpointStatus.COMPLETE
        checkpoint.status = status
        checkpoint.next_start_offset = 0
        self._checkpoints.commit()

    def _save_page(self, run: _SourceRun, page: list[FetchedPaper]) -> None:
        # Citation lookups are slow, so build every paper before staging any of them.
        new_papers: dict[str, Paper] = {}
        for fetched in page:
            if fetched.external_id in new_papers or self._papers.exists(fetched.external_id):
                run.skipped += 1
                continue
            new_papers[fetched.external_id] = self._build_paper(run, fetched)
        for paper in new_papers.values():
            self._papers.add(paper)
        run.added += len(new_papers)

    def _build_paper(self, run: _SourceRun, fetched: FetchedPaper) -> Paper:
        decision = run.classifier.decide(fetched)
        return Paper(
            external_id=fetched.external_id,
            source_id=run.source.id,
            title=fetched.title,
            abstract=fetched.abstract,
            authors=fetched.authors,
            published_at=fetched.published_at,
            category_id=decision.category_id,
            category_method=decision.method,
            citation_count=self._citations.citation_count(fetched.external_id),
            paper_url=fetched.url,
            ai_summary=self._ai.summarize(fetched.title, fetched.abstract),
        )

    def _window_start(self, checkpoint: FetchCheckpoint) -> datetime:
        """The last successful pass minus an overlap, or the lookback for a first pass.

        arXiv dates a paper by submission but lists it days later, hence the overlap.
        """
        if checkpoint.last_successful_at is not None:
            overlap = timedelta(days=self._settings.overlap_days)
            return as_utc(checkpoint.last_successful_at) - overlap
        started = as_utc(checkpoint.run_started_at or utc_now())
        return started - timedelta(days=self._settings.default_lookback_days)

    def _finish(
        self,
        source: Source,
        log: FetchLog,
        source_status: SourceStatus,
        *,
        run: _SourceRun | None = None,
        error_message: str | None = None,
    ) -> FetchLog:
        """Record the outcome on the source and the fetch log.

        Papers saved before a failure stay saved and are counted, so the log is accurate.
        """
        succeeded = source_status == SourceStatus.OK
        if not succeeded:
            logger.error("Fetch from %s failed: %s", source.name, error_message)
        source.last_status = source_status
        source.last_accessed_at = utc_now()
        self._apply_circuit_breaker(source, succeeded)
        self._sources.save(source)
        return self._fetch_logs.finish(
            log,
            FetchStatus.SUCCEEDED if succeeded else FetchStatus.FAILED,
            papers_added=run.added if run else 0,
            papers_skipped=run.skipped if run else 0,
            error_message=error_message,
        )

    def _apply_circuit_breaker(self, source: Source, succeeded: bool) -> None:
        """Pause a source for a while after too many failed runs in a row."""
        source.consecutive_failures = 0 if succeeded else source.consecutive_failures + 1
        if source.consecutive_failures >= self._settings.source_failure_limit:
            pause = timedelta(hours=self._settings.source_pause_hours)
            source.paused_until = utc_now() + pause
            source.consecutive_failures = 0
            logger.error("%s paused until %s", source.name, source.paused_until.isoformat())
