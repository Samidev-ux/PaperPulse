from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from server.core.database import Base
from server.domain.enums import CheckpointStatus


class FetchCheckpoint(Base):
    """How far the fetch of one category from one source has got."""

    __tablename__ = "fetch_checkpoints"
    __table_args__ = (UniqueConstraint("source_id", "category_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    last_successful_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    run_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_start_offset: Mapped[int] = mapped_column(default=0)
    status: Mapped[CheckpointStatus] = mapped_column(
        Enum(CheckpointStatus, native_enum=False), default=CheckpointStatus.COMPLETE
    )
