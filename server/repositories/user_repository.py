from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server.domain.enums import Role
from server.models import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, user_id: int) -> User | None:
        return self._session.get(User, user_id)

    def find_by_email(self, email: str) -> User | None:
        statement = select(User).where(func.lower(User.email) == email.lower())
        return self._session.scalars(statement).first()

    def find_by_username(self, username: str) -> User | None:
        statement = select(User).where(func.lower(User.username) == username.lower())
        return self._session.scalars(statement).first()

    def list_by_role(self, role: Role) -> list[User]:
        return list(self._session.scalars(select(User).where(User.role == role)))

    def save(self, user: User) -> None:
        self._session.add(user)
        self._session.commit()

    def add(self, user: User) -> User:
        self._session.add(user)
        self._session.commit()
        self._session.refresh(user)
        return user
