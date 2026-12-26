"""Database engine, session factory and the declarative base for all models."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from server.repositories.sql_functions import register_sqlite_functions

SQLITE_PREFIX = "sqlite"


class Base(DeclarativeBase):
    """Base class for every ORM model."""


def build_engine(database_url: str) -> Engine:
    """Create an engine; SQLite needs cross-thread access for the background fetch."""
    if not database_url.startswith(SQLITE_PREFIX):
        return create_engine(database_url)
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    register_sqlite_functions(engine)
    return engine


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create the session factory used by requests and background jobs."""
    return sessionmaker(bind=engine, expire_on_commit=False)


def session_scope(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """Yield a session that is always closed, for use as a FastAPI dependency."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
