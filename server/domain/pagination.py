"""One page of a list, used by every list endpoint."""

from collections.abc import Sequence
from dataclasses import dataclass

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@dataclass(frozen=True)
class PageRequest:
    page: int = 1
    page_size: int = DEFAULT_PAGE_SIZE

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


@dataclass(frozen=True)
class Page[T]:
    items: list[T]
    total: int
    request: PageRequest


def paginate[T](items: Sequence[T], request: PageRequest) -> Page[T]:
    """Cut one page out of a list that is already in memory."""
    selected = list(items[request.offset : request.offset + request.page_size])
    return Page(selected, len(items), request)
