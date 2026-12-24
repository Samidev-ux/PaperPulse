from sqlalchemy import select
from sqlalchemy.orm import Session

from server.models import Paper


class PaperRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, external_id: str) -> bool:
        statement = select(Paper.id).where(Paper.external_id == external_id)
        return self._session.scalars(statement).first() is not None

    def add(self, paper: Paper) -> None:
        """Stage a new paper; it is committed with the page's checkpoint."""
        self._session.add(paper)
