"""A user's reading list."""

from server.domain.enums import ReadingStatus
from server.domain.exceptions import ConflictError, InvalidInputError, NotFoundError
from server.domain.pagination import Page, PageRequest
from server.domain.reading_rules import can_change
from server.models import Paper, ReadingItem
from server.repositories.paper_repository import PaperRepository
from server.repositories.reading_list_repository import ReadingListRepository


class ReadingListService:
    def __init__(self, items: ReadingListRepository, papers: PaperRepository) -> None:
        self._items = items
        self._papers = papers

    def save_paper(self, user_id: int, paper_id: int) -> None:
        if not self._papers.exists_id(paper_id):
            raise NotFoundError(f"Paper {paper_id} not found.")
        if self._items.find(user_id, paper_id):
            raise ConflictError("This paper is already on your reading list.")
        self._items.save(ReadingItem(user_id=user_id, paper_id=paper_id))

    def change_status(self, user_id: int, paper_id: int, status: ReadingStatus) -> None:
        item = self._items.find(user_id, paper_id)
        if item is None:
            raise NotFoundError("This paper is not on your reading list.")
        if not can_change(item.status, status):
            raise InvalidInputError(f"Cannot change the status from {item.status} to {status}.")
        item.status = status
        self._items.save(item)

    def list_items(
        self, user_id: int, status: ReadingStatus | None, request: PageRequest
    ) -> Page[tuple[ReadingItem, Paper]]:
        return self._items.list_for_user(user_id, status, request)
