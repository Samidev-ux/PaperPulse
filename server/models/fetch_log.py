from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from server.core.clock import utc_now
from server.core.database import Base
from server.domain.enums import FetchStatus, FetchTrigger


class FetchLog(Base):
    """One fetch run against one source."""

    __tablename__ = "fetch_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    trigger: Mapped[FetchTrigger] = mapped_column(Enum(FetchTrigger, native_enum=False))
    status: Mapped[FetchStatus] = mapped_column(
        Enum(FetchStatus, native_enum=False), default=FetchStatus.RUNNING
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    papers_added: Mapped[int] = mapped_column(default=0)
    papers_skipped: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
