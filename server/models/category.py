from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from server.core.database import Base

NAME_MAX_LENGTH = 50


class Category(Base):
    """A paper topic, defined by source category codes (such as cs.CL) and keywords."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), unique=True)
    source_codes: Mapped[list[str]] = mapped_column(JSON, default=list)
    keywords: Mapped[list[str]] = mapped_column(JSON, default=list)
