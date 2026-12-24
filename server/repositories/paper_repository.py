from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.models import Paper


class PaperRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, external_id: str) -> bool:
        statement = select(Paper.id).where(Paper.external_id == external_id)
        return self._session.scalars(statement).first() is not None

    def add_if_new(self, paper: Paper) -> bool:
        """Save the paper. Returns False if it already exists, so saving twice is safe."""
        if self.exists(paper.external_id):
            return False
        self._session.add(paper)
        try:
            self._session.commit()
        except IntegrityError:  # another writer saved it between the check and the commit
            self._session.rollback()
            return False
        return True
