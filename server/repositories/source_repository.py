from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import SourceKind
from server.models import Source


class SourceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Source]:
        return list(self._session.scalars(select(Source).order_by(Source.id)))

    def list_active(self, kind: SourceKind) -> list[Source]:
        """Active sources of a kind, leaving out any the circuit breaker has paused."""
        statement = select(Source).where(
            Source.kind == kind,
            Source.is_active.is_(True),
            or_(Source.paused_until.is_(None), Source.paused_until <= utc_now()),
        )
        return list(self._session.scalars(statement.order_by(Source.id)))

    def get(self, source_id: int) -> Source | None:
        return self._session.get(Source, source_id)

    def find_by_name(self, name: str) -> Source | None:
        return self._session.scalars(select(Source).where(Source.name == name)).first()

    def save(self, source: Source) -> Source:
        self._session.add(source)
        self._session.commit()
        self._session.refresh(source)
        return source
