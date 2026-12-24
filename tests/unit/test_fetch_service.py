"""FetchService against fake sources and a real SQLite session."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import CategoryMethod, FetchStatus, FetchTrigger, SourceStatus
from server.models import Paper, Source
from server.repositories.category_repository import CategoryRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.services.citation_enricher import CitationEnricher
from server.services.fetch_service import FetchService, FetchSettings
from server.sources.base import CitationLookup, FetchedPaper, PaperSource
from server.sources.errors import (
    SourceAuthError,
    SourceError,
    SourceParseError,
    SourceUnavailableError,
)

PAGE_SIZE = 2
SETTINGS = FetchSettings(page_size=PAGE_SIZE, max_pages_per_category=5, default_lookback_days=2)


def paper(external_id: str, hours_old: int, code: str = "cs.CL") -> FetchedPaper:
    return FetchedPaper(
        external_id=external_id,
        title=f"Paper {external_id}",
        abstract="An abstract.",
        published_at=utc_now() - timedelta(hours=hours_old),
        url=f"http://arxiv.org/abs/{external_id}",
        category_codes=[code],
    )


class FakePaperSource(PaperSource):
    """Serves the same newest-first list for every code, page by page."""

    def __init__(self, papers: list[FetchedPaper], error: SourceError | None = None) -> None:
        self._papers = papers
        self._error = error
        self.pages_requested: dict[str, int] = {}

    def fetch_page(self, category_code: str, start: int, page_size: int) -> list[FetchedPaper]:
        if self._error is not None:
            raise self._error
        self.pages_requested[category_code] = self.pages_requested.get(category_code, 0) + 1
        return [p for p in self._papers if category_code in p.category_codes][
            start : start + page_size
        ]


class FailingCitations(CitationLookup):
    def citation_count(self, external_id: str) -> int | None:
        raise SourceUnavailableError("citations are down")


def build_service(
    session: Session, source: PaperSource, citations: CitationLookup | None = None
) -> FetchService:
    return FetchService(
        sources=SourceRepository(session),
        categories=CategoryRepository(session),
        papers=PaperRepository(session),
        fetch_logs=FetchLogRepository(session),
        paper_source_factory=lambda _source: source,
        citations=CitationEnricher(citations),
        settings=SETTINGS,
    )


def paper_count(session: Session) -> int:
    return session.scalar(select(func.count(Paper.id))) or 0


def arxiv(session: Session) -> Source:
    found = SourceRepository(session).find_by_name("arXiv")
    assert found is not None
    return found


def test_saves_new_papers_and_categorises_them(seeded: Session) -> None:
    source = FakePaperSource([paper("a", 1), paper("b", 2)])
    [log] = build_service(seeded, source).run(FetchTrigger.ADMIN)

    assert (log.status, log.papers_added) == (FetchStatus.SUCCEEDED, 2)
    saved = seeded.scalars(select(Paper)).all()
    assert {p.category_method for p in saved} == {CategoryMethod.SOURCE}
    assert arxiv(seeded).last_status == SourceStatus.OK


def test_running_twice_never_duplicates(seeded: Session) -> None:
    source = FakePaperSource([paper("a", 1)])
    build_service(seeded, source).run(FetchTrigger.ADMIN)
    [second] = build_service(seeded, source).run(FetchTrigger.ADMIN)

    assert paper_count(seeded) == 1
    assert second.papers_added == 0


def test_stops_paging_at_papers_older_than_the_window(seeded: Session) -> None:
    newest_first = [paper("a", 1), paper("b", 2), paper("c", 100), paper("d", 101)]
    source = FakePaperSource(newest_first)
    build_service(seeded, source).run(FetchTrigger.ADMIN)

    assert paper_count(seeded) == 2  # c and d are older than the 2-day window
    assert source.pages_requested["cs.CL"] == 2  # page 2 showed old papers, so no page 3


def test_auth_failure_marks_the_source(seeded: Session) -> None:
    source = FakePaperSource([], error=SourceAuthError("HTTP 401"))
    [log] = build_service(seeded, source).run(FetchTrigger.ADMIN)

    assert log.status == FetchStatus.FAILED
    assert arxiv(seeded).last_status == SourceStatus.AUTH_FAILED


def test_failed_run_does_not_move_the_window_forward(seeded: Session) -> None:
    build_service(seeded, FakePaperSource([], error=SourceUnavailableError("down"))).run(
        FetchTrigger.ADMIN
    )
    assert FetchLogRepository(seeded).last_successful(arxiv(seeded).id) is None


def test_citation_failure_does_not_stop_the_fetch(seeded: Session) -> None:
    source = FakePaperSource([paper("a", 1)])
    [log] = build_service(seeded, source, FailingCitations()).run(FetchTrigger.ADMIN)

    assert log.status == FetchStatus.SUCCEEDED
    saved = seeded.scalars(select(Paper)).one()
    assert saved.citation_count == 0


def test_inactive_source_is_skipped(seeded: Session) -> None:
    source_row = arxiv(seeded)
    source_row.is_active = False
    SourceRepository(seeded).save(source_row)

    assert build_service(seeded, FakePaperSource([paper("a", 1)])).run(FetchTrigger.ADMIN) == []


class BrokenFirstPage(FakePaperSource):
    def fetch_page(self, category_code: str, start: int, page_size: int) -> list[FetchedPaper]:
        if start == 0:
            raise SourceParseError("bad XML")
        return super().fetch_page(category_code, start, page_size)


class RejectedCitations(CitationLookup):
    calls = 0

    def citation_count(self, external_id: str) -> int | None:
        self.calls += 1
        raise SourceAuthError("HTTP 403")


def test_unreadable_page_is_skipped_and_the_run_is_failed(seeded: Session) -> None:
    source = BrokenFirstPage([paper("a", 1), paper("b", 2), paper("c", 3)])
    [log] = build_service(seeded, source).run(FetchTrigger.ADMIN)

    assert (log.status, log.papers_added) == (FetchStatus.FAILED, 1)


def test_window_overlaps_the_last_successful_run(seeded: Session) -> None:
    build_service(seeded, FakePaperSource([])).run(FetchTrigger.ADMIN)
    announced_late = FakePaperSource([paper("late", 48)])
    build_service(seeded, announced_late).run(FetchTrigger.ADMIN)

    assert paper_count(seeded) == 1


def test_rejected_citation_key_is_reported_once(seeded: Session) -> None:
    lookup, failures = RejectedCitations(), []
    enricher = CitationEnricher(lookup, on_auth_failure=lambda: failures.append(True))

    assert [enricher.citation_count("a"), enricher.citation_count("b")] == [0, 0]
    assert (lookup.calls, len(failures)) == (1, 1)
