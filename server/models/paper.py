from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from server.core.clock import utc_now
from server.core.database import Base
from server.domain.enums import CategoryMethod

EXTERNAL_ID_MAX_LENGTH = 64
TITLE_MAX_LENGTH = 500
URL_MAX_LENGTH = 300


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), unique=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    abstract: Mapped[str] = mapped_column(Text)
    authors: Mapped[list[str]] = mapped_column(JSON, default=list)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    category_method: Mapped[CategoryMethod] = mapped_column(
        Enum(CategoryMethod, native_enum=False), default=CategoryMethod.NONE
    )
    citation_count: Mapped[int] = mapped_column(default=0)
    paper_url: Mapped[str] = mapped_column(String(URL_MAX_LENGTH))
    ai_summary: Mapped[str | None] = mapped_column(Text)
    summary_by_ai: Mapped[bool] = mapped_column(default=False)
    summary_tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    citations_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    alerts_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
