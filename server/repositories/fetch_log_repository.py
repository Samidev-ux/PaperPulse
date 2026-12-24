from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import FetchStatus, FetchTrigger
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

    def last_successful(self, source_id: int) -> FetchLog | None:
        statement = (
            select(FetchLog)
            .where(FetchLog.source_id == source_id, FetchLog.status == FetchStatus.SUCCEEDED)
            .order_by(FetchLog.started_at.desc())
        )
        return self._session.scalars(statement).first()

    def list_recent(self, limit: int) -> list[FetchLog]:
        statement = select(FetchLog).order_by(FetchLog.started_at.desc()).limit(limit)
        return list(self._session.scalars(statement))
