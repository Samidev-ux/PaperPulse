from sqlalchemy import select
from sqlalchemy.orm import Session

from server.models import Rating, Reaction


class FeedbackRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_rating(self, user_id: int, paper_id: int) -> Rating | None:
        statement = select(Rating).where(Rating.user_id == user_id, Rating.paper_id == paper_id)
        return self._session.scalars(statement).first()

    def find_reaction(self, user_id: int, paper_id: int) -> Reaction | None:
        statement = select(Reaction).where(
            Reaction.user_id == user_id, Reaction.paper_id == paper_id
        )
        return self._session.scalars(statement).first()

    def save(self, entry: Rating | Reaction) -> None:
        self._session.add(entry)
        self._session.commit()

    def delete(self, entry: Rating | Reaction) -> None:
        self._session.delete(entry)
        self._session.commit()
