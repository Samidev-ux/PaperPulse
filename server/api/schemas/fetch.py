from datetime import datetime

from server.api.schemas.base import ApiModel
from server.domain.enums import FetchStatus, FetchTrigger
from server.models import FetchLog


class FetchLogResponse(ApiModel):
    fetch_log_id: int
    source_id: int
    trigger: FetchTrigger
    status: FetchStatus
    started_at: datetime
    finished_at: datetime | None
    papers_added: int
    papers_skipped: int
    error_message: str | None

    @classmethod
    def from_log(cls, log: FetchLog) -> "FetchLogResponse":
        return cls(
            fetch_log_id=log.id,
            source_id=log.source_id,
            trigger=log.trigger,
            status=log.status,
            started_at=log.started_at,
            finished_at=log.finished_at,
            papers_added=log.papers_added,
            papers_skipped=log.papers_skipped,
            error_message=log.error_message,
        )
