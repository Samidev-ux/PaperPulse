from sqlalchemy import select
from sqlalchemy.orm import Session

from server.models import FetchCheckpoint


class CheckpointRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_or_create(self, source_id: int, category_id: int) -> FetchCheckpoint:
        statement = select(FetchCheckpoint).where(
            FetchCheckpoint.source_id == source_id, FetchCheckpoint.category_id == category_id
        )
        found = self._session.scalars(statement).first()
        if found is not None:
            return found
        checkpoint = FetchCheckpoint(
            source_id=source_id, category_id=category_id, next_start_offset=0
        )
        self._session.add(checkpoint)
        self._session.commit()
        return checkpoint

    def commit(self) -> None:
        """Commit the checkpoint together with the papers added in the same session."""
        self._session.commit()
