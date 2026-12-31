from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from server.core.database import Base
from server.domain.enums import FetchTrigger

LOCK_ROW_ID = 1
TOKEN_LENGTH = 32


class FetchLock(Base):
    """A single row that lets only one fetch run at a time."""

    __tablename__ = "fetch_lock"

    id: Mapped[int] = mapped_column(primary_key=True)
    is_locked: Mapped[bool] = mapped_column(default=False)
    locked_by: Mapped[FetchTrigger | None] = mapped_column(Enum(FetchTrigger, native_enum=False))
    owner_token: Mapped[str | None] = mapped_column(String(TOKEN_LENGTH))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
