from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import CurrentClaims, PageDep, get_reading_list_service
from server.api.schemas.base import MessageResponse
from server.api.schemas.pagination import PageResponse, page_response
from server.api.schemas.papers import ReadingItemResponse, SavePaperRequest, StatusRequest
from server.domain.enums import ReadingStatus
from server.services.reading_list_service import ReadingListService

router = APIRouter(prefix="/api/reading-list", tags=["reading list"])

ReadingListDep = Annotated[ReadingListService, Depends(get_reading_list_service)]


@router.get("")
def list_reading_list(
    claims: CurrentClaims,
    reading_list: ReadingListDep,
    page: PageDep,
    status: ReadingStatus | None = None,
) -> PageResponse[ReadingItemResponse]:
    """List your saved papers."""
    items = reading_list.list_items(claims.user_id, status, page)
    return page_response(items, ReadingItemResponse.from_row)


@router.post("", status_code=HTTPStatus.CREATED)
def save_paper(
    body: SavePaperRequest, claims: CurrentClaims, reading_list: ReadingListDep
) -> MessageResponse:
    """Save a paper; 409 if already saved."""
    reading_list.save_paper(claims.user_id, body.paper_id)
    return MessageResponse(message="Added to your reading list.")


@router.patch("/{paper_id}")
def change_status(
    paper_id: int, body: StatusRequest, claims: CurrentClaims, reading_list: ReadingListDep
) -> MessageResponse:
    """Move a saved paper to its next status."""
    reading_list.change_status(claims.user_id, paper_id, body.status)
    return MessageResponse(message="Status updated.")


@router.delete("/{paper_id}")
def remove_paper(
    paper_id: int, claims: CurrentClaims, reading_list: ReadingListDep
) -> MessageResponse:
    """Take a paper off your reading list."""
    reading_list.remove(claims.user_id, paper_id)
    return MessageResponse(message="Removed from your reading list.")
