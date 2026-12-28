from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server.domain.enums import ReadingStatus
from server.domain.pagination import Page, PageRequest
from server.models import Paper, ReadingItem


class ReadingListRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find(self, user_id: int, paper_id: int) -> ReadingItem | None:
        statement = select(ReadingItem).where(
            ReadingItem.user_id == user_id, ReadingItem.paper_id == paper_id
        )
        return self._session.scalars(statement).first()

    def list_for_user(
        self, user_id: int, status: ReadingStatus | None, request: PageRequest
    ) -> Page[tuple[ReadingItem, Paper]]:
        conditions = [ReadingItem.user_id == user_id]
        if status is not None:
            conditions.append(ReadingItem.status == status)
        total = self._session.scalar(select(func.count(ReadingItem.id)).where(*conditions)) or 0
        statement = (
            select(ReadingItem, Paper)
            .join(Paper, Paper.id == ReadingItem.paper_id)
            .where(*conditions)
            .order_by(ReadingItem.saved_at.desc(), ReadingItem.id.desc())
            .offset(request.offset)
            .limit(request.page_size)
        )
        rows = [(item, paper) for item, paper in self._session.execute(statement)]
        return Page(rows, total, request)

    def save(self, item: ReadingItem) -> None:
        self._session.add(item)
        self._session.commit()

    def delete(self, item: ReadingItem) -> None:
        self._session.delete(item)
        self._session.commit()
