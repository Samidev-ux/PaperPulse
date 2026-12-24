"""Fetches new papers from every active paper source and stores them."""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from server.core.clock import as_utc, utc_now
from server.domain.enums import FetchStatus, FetchTrigger, SourceKind, SourceStatus
from server.models import Category, FetchLog, Paper, Source
from server.repositories.category_repository import CategoryRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.category_engine import CategoryEngine
from server.services.citation_enricher import CitationEnricher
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


@dataclass
class _SourceRun:
    """The state of one source's fetch, shared by the steps of that fetch."""

    source: Source
    paper_source: PaperSource
    engine: CategoryEngine
    window_start: datetime
    added: int = 0
    skipped: int = 0
    problems: list[str] = field(default_factory=list)


class FetchService:
    """Runs one fetch: every active paper source, every category code, newest papers first."""

    def __init__(
        self,
        *,
        sources: SourceRepository,
        categories: CategoryRepository,
        papers: PaperRepository,
        fetch_logs: FetchLogRepository,
        paper_source_factory: PaperSourceFactory,
        citations: CitationEnricher,
        settings: FetchSettings,
    ) -> None:
        self._sources = sources
        self._categories = categories
        self._papers = papers
        self._fetch_logs = fetch_logs
        self._paper_source_factory = paper_source_factory
        self._citations = citations
        self._settings = settings

    def run(self, trigger: FetchTrigger) -> list[FetchLog]:
        categories = self._categories.list_all()
        engine = CategoryEngine(categories)
        codes = _all_source_codes(categories)
        return [
            self._fetch_source(source, engine, codes, trigger)
            for source in self._sources.list_active(SourceKind.PAPERS)
        ]

    def _fetch_source(
        self, source: Source, engine: CategoryEngine, codes: list[str], trigger: FetchTrigger
    ) -> FetchLog:
        log = self._fetch_logs.start(source.id, trigger)
        window_start = self._window_start(source.id)
        logger.info("Fetching %s since %s", source.name, window_start.isoformat())

        try:
            paper_source = self._paper_source_factory(source)
        except SourceError as error:
            return self._finish(source, log, SourceStatus.FAILED, error_message=str(error))

        run = _SourceRun(source, paper_source, engine, window_start)
        message: str | None = None
        try:
            for code in codes:
                self._fetch_code(run, code)
        except SourceAuthError as error:
            status, message = SourceStatus.AUTH_FAILED, str(error)
        except SourceError as error:
            status, message = SourceStatus.FAILED, str(error)
        else:
            # A skipped request fails the run, so the window stays put and it is retried.
            status = SourceStatus.FAILED if run.problems else SourceStatus.OK
            message = "; ".join(run.problems[:3]) or None
        return self._finish(source, log, status, run=run, error_message=message)

    def _fetch_code(self, run: _SourceRun, code: str) -> None:
        """Read pages until a paper older than the window appears or the pages run out."""
        page_size = self._settings.page_size
        for page in range(self._settings.max_pages_per_category):
            try:
                batch = run.paper_source.fetch_page(
                    code, start=page * page_size, page_size=page_size
                )
            except SourceRequestError as error:  # 400/404: skip this query
                run.problems.append(str(error))
                return
            except SourceParseError as error:  # unreadable page: skip it, read the next
                run.problems.append(str(error))
                continue
            in_window = [paper for paper in batch if paper.published_at >= run.window_start]
            for fetched in in_window:
                self._save(run, fetched)
            reached_older_papers = len(in_window) < len(batch)
            if reached_older_papers or len(batch) < page_size:
                return

    def _save(self, run: _SourceRun, fetched: FetchedPaper) -> None:
        if self._papers.exists(fetched.external_id):
            run.skipped += 1
            return
        decision = run.engine.decide(fetched.category_codes, fetched.title, fetched.abstract)
        paper = Paper(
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
        )
        if self._papers.add_if_new(paper):
            run.added += 1
        else:
            run.skipped += 1

    def _window_start(self, source_id: int) -> datetime:
        """The last successful run minus an overlap; a failed run does not move this forward.

        arXiv dates a paper by submission but lists it days later, hence the overlap.
        """
        last_success = self._fetch_logs.last_successful(source_id)
        if last_success is not None:
            return as_utc(last_success.started_at) - timedelta(days=self._settings.overlap_days)
        return utc_now() - timedelta(days=self._settings.default_lookback_days)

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
        self._sources.save(source)
        return self._fetch_logs.finish(
            log,
            FetchStatus.SUCCEEDED if succeeded else FetchStatus.FAILED,
            papers_added=run.added if run else 0,
            papers_skipped=run.skipped if run else 0,
            error_message=error_message,
        )


def _all_source_codes(categories: list[Category]) -> list[str]:
    """Every distinct source code across categories, in a stable order."""
    codes: list[str] = []
    for category in categories:
        codes.extend(code for code in category.source_codes if code not in codes)
    return codes
