from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from server.core.database import Base
from server.domain.enums import SourceKind, SourceStatus

NAME_MAX_LENGTH = 60
URL_MAX_LENGTH = 300
STORED_API_KEY_MAX_LENGTH = 500  # encrypted keys are longer than the keys


class Source(Base):
    """An external API the server calls, with its credentials and last known status."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), unique=True)
    kind: Mapped[SourceKind] = mapped_column(Enum(SourceKind, native_enum=False))
    base_url: Mapped[str] = mapped_column(String(URL_MAX_LENGTH))
    api_key: Mapped[str] = mapped_column(String(STORED_API_KEY_MAX_LENGTH), default="")
    is_active: Mapped[bool] = mapped_column(default=True)
    last_status: Mapped[SourceStatus] = mapped_column(
        Enum(SourceStatus, native_enum=False), default=SourceStatus.NEVER_RUN
    )
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consecutive_failures: Mapped[int] = mapped_column(default=0)
    paused_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
