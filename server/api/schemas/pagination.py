from collections.abc import Callable

from server.api.schemas.base import ApiModel
from server.domain.pagination import Page


class PageResponse[T](ApiModel):
    items: list[T]
    total: int
    page: int
    page_size: int


def page_response[S, T](page: Page[S], convert: Callable[[S], T]) -> PageResponse[T]:
    return PageResponse(
        items=[convert(item) for item in page.items],
        total=page.total,
        page=page.request.page,
        page_size=page.request.page_size,
    )
