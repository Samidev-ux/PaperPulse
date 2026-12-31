from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server.models import Category


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Category]:
        return list(self._session.scalars(select(Category).order_by(Category.name)))

    def find_by_name(self, name: str) -> Category | None:
        statement = select(Category).where(func.lower(Category.name) == name.lower())
        return self._session.scalars(statement).first()

    def add(self, category: Category) -> Category:
        self._session.add(category)
        self._session.commit()
        self._session.refresh(category)
        return category
