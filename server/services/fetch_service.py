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
from server.models import Category, FetchCheckpoint, FetchLog, Source
from server.repositories.category_repository import CategoryRepository
from server.repositories.checkpoint_repository import CheckpointRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.citation_enricher import CitationEnricher
from server.services.paper_classifier import PaperClassifier
from server.services.paper_saver import PaperSaver
from server.services.source_health import CircuitBreakerPolicy, record_outcome
from server.sources.base import FetchedPaper, PaperSource
from server.sources.errors import (
    SourceAuthError,
    SourceError,
    SourceParseError,
    SourceRequestError,
)
from server.sources.registry import PaperSourceFactory

logger = logging.getLogger(__name__)

MAX_REPORTED_PROBLEMS = 3


@dataclass(frozen=True)
class FetchSettings:
    page_size: int
    max_pages_per_category: int
    default_lookback_days: int
    overlap_days: int = 4
    breaker: CircuitBreakerPolicy = CircuitBreakerPolicy()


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
        self._fetch_logs = fetch_logs
        self._checkpoints = checkpoints
        self._paper_source_factory = paper_source_factory
        self._saver = PaperSaver(papers, citations, ai)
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
        logs = []
        for source in self._sources.list_active(SourceKind.PAPERS):
            log = self._fetch_logs.start(source.id, trigger)
            logger.info("Fetching %s", source.name)
            logs.append(self._fetch_source(log, source, wanted, classifier, heartbeat))
        return logs

    def _fetch_source(
        self,
        log: FetchLog,
        source: Source,
        categories: list[Category],
        classifier: PaperClassifier,
        heartbeat: Callable[[], None],
    ) -> FetchLog:
        message: str | None
        try:
            paper_source = self._paper_source_factory(source)
        except SourceError as error:
            run = None
            status, message = SourceStatus.FAILED, str(error)
        else:
            run = _SourceRun(source, paper_source, classifier, heartbeat)
            status, message = self._fetch_categories(run, categories)

        if status != SourceStatus.OK:
            logger.error("Fetch from %s failed: %s", source.name, message)
        record_outcome(source, status, self._settings.breaker)
        self._sources.save(source)
        # Papers saved before a failure stay saved and are counted, so the log is accurate.
        return self._fetch_logs.finish(
            log,
            FetchStatus.SUCCEEDED if status == SourceStatus.OK else FetchStatus.FAILED,
            papers_added=run.added if run else 0,
            papers_skipped=run.skipped if run else 0,
            error_message=message,
        )

    def _fetch_categories(
        self, run: _SourceRun, categories: list[Category]
    ) -> tuple[SourceStatus, str | None]:
        try:
            for category in categories:
                self._fetch_category(run, category)
        except SourceAuthError as error:
            return SourceStatus.AUTH_FAILED, str(error)
        except SourceError as error:
            return SourceStatus.FAILED, str(error)
        if run.problems:  # a skipped request fails the run, so the window stays put
            return SourceStatus.FAILED, "; ".join(run.problems[:MAX_REPORTED_PROBLEMS])
        return SourceStatus.OK, None

    def _fetch_category(self, run: _SourceRun, category: Category) -> None:
        """Read pages from the checkpoint until papers get older than the window.

        If the page limit is reached first, the next run carries on from the saved offset.
        """
        checkpoint = self._checkpoints.get_or_create(run.source.id, category.id)
        if checkpoint.next_start_offset == 0:
            checkpoint.run_started_at = utc_now()
            checkpoint.status = CheckpointStatus.IN_PROGRESS
        window_start = self._window_start(checkpoint)

        for _ in range(self._settings.max_pages_per_category):
            run.heartbeat()
            try:
                batch = run.paper_source.fetch_page(
                    category.source_codes, checkpoint.next_start_offset, self._settings.page_size
                )
            except SourceRequestError as error:  # 400/404: skip this category
                run.problems.append(str(error))
                self._close(checkpoint, CheckpointStatus.INCOMPLETE)
                return
            except SourceParseError as error:  # unreadable page: skip it, read the next
                run.problems.append(str(error))
                checkpoint.status = CheckpointStatus.INCOMPLETE
                self._advance(checkpoint)
                continue
            if self._save_page(run, checkpoint, batch, window_start):
                return

        if checkpoint.status == CheckpointStatus.INCOMPLETE:
            self._close(checkpoint, CheckpointStatus.INCOMPLETE)

    def _save_page(
        self,
        run: _SourceRun,
        checkpoint: FetchCheckpoint,
        batch: list[FetchedPaper],
        window_start: datetime,
    ) -> bool:
        """Save the page and move the checkpoint. Returns True when the category is done."""
        in_window = [paper for paper in batch if paper.published_at >= window_start]
        result = self._saver.stage_new(run.source.id, run.classifier, in_window)
        run.added += result.added
        run.skipped += result.skipped

        reached_older_papers = len(in_window) < len(batch)
        if reached_older_papers or len(batch) < self._settings.page_size:
            self._close(checkpoint, checkpoint.status)
            return True
        self._advance(checkpoint)
        return False

    def _advance(self, checkpoint: FetchCheckpoint) -> None:
        checkpoint.next_start_offset += self._settings.page_size
        self._checkpoints.commit()

    def _close(self, checkpoint: FetchCheckpoint, status: CheckpointStatus) -> None:
        """End a category's pass. The window moves only if nothing was skipped."""
        if status == CheckpointStatus.IN_PROGRESS:
            checkpoint.last_successful_at = checkpoint.run_started_at
            status = CheckpointStatus.COMPLETE
        checkpoint.status = status
        checkpoint.next_start_offset = 0
        self._checkpoints.commit()

    def _window_start(self, checkpoint: FetchCheckpoint) -> datetime:
        """The last successful pass minus an overlap, or the lookback for a first pass.

        arXiv dates a paper by submission but lists it days later, hence the overlap.
        """
        if checkpoint.last_successful_at is not None:
            overlap = timedelta(days=self._settings.overlap_days)
            return as_utc(checkpoint.last_successful_at) - overlap
        started = as_utc(checkpoint.run_started_at or utc_now())
        return started - timedelta(days=self._settings.default_lookback_days)
