from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from server.core.clock import utc_now
from server.core.database import Base
from server.domain.enums import ReactionKind, ReadingStatus
from server.domain.rating_rules import MAX_STARS, MIN_STARS, REVIEW_MAX_LENGTH


class Rating(Base):
    """One user's stars and optional review for one paper."""

    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("user_id", "paper_id"),
        CheckConstraint(f"stars BETWEEN {MIN_STARS} AND {MAX_STARS}", name="ck_ratings_stars"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"), index=True)
    stars: Mapped[int]
    review: Mapped[str | None] = mapped_column(String(REVIEW_MAX_LENGTH))
    rated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Reaction(Base):
    """One user's like or dislike of one paper."""

    __tablename__ = "reactions"
    __table_args__ = (UniqueConstraint("user_id", "paper_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"), index=True)
    kind: Mapped[ReactionKind] = mapped_column(Enum(ReactionKind, native_enum=False))


class ReadingItem(Base):
    """A paper on a user's reading list."""

    __tablename__ = "reading_items"
    __table_args__ = (UniqueConstraint("user_id", "paper_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"))
    status: Mapped[ReadingStatus] = mapped_column(
        Enum(ReadingStatus, native_enum=False), default=ReadingStatus.UNREAD
    )
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
