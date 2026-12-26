from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import FetchStatus, FetchTrigger
from server.domain.pagination import Page, PageRequest
from server.models import FetchLog


class FetchLogRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def start(self, source_id: int, trigger: FetchTrigger) -> FetchLog:
        log = FetchLog(source_id=source_id, trigger=trigger, status=FetchStatus.RUNNING)
        self._session.add(log)
        self._session.commit()
        self._session.refresh(log)
        return log

    def finish(
        self,
        log: FetchLog,
        status: FetchStatus,
        papers_added: int,
        papers_skipped: int,
        error_message: str | None = None,
    ) -> FetchLog:
        log.status = status
        log.finished_at = utc_now()
        log.papers_added = papers_added
        log.papers_skipped = papers_skipped
        log.error_message = error_message
        self._session.commit()
        return log

    def mark_running_as_interrupted(self) -> None:
        statement = (
            update(FetchLog)
            .where(FetchLog.status == FetchStatus.RUNNING)
            .values(status=FetchStatus.INTERRUPTED, finished_at=utc_now())
        )
        self._session.execute(statement)
        self._session.commit()

    def list_recent(self, request: PageRequest) -> Page[FetchLog]:
        total = self._session.scalar(select(func.count(FetchLog.id))) or 0
        statement = (
            select(FetchLog)
            .order_by(FetchLog.started_at.desc(), FetchLog.id.desc())
            .offset(request.offset)
            .limit(request.page_size)
        )
        return Page(list(self._session.scalars(statement)), total, request)
