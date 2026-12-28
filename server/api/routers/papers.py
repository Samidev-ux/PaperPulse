"""Browsing, search and feedback on papers, for any logged-in user."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from server.api.dependencies import (
    CurrentClaims,
    PageDep,
    get_feedback_service,
    get_paper_service,
)
from server.api.schemas.base import MessageResponse
from server.api.schemas.pagination import PageResponse, page_response
from server.api.schemas.papers import (
    PaperDetailResponse,
    PaperResponse,
    RatingRequest,
    ReactionRequest,
)
from server.domain.enums import PaperSort
from server.repositories.paper_search import PaperFilter
from server.services.feedback_service import FeedbackService
from server.services.paper_service import PaperService

router = APIRouter(prefix="/api/papers", tags=["papers"])

PaperServiceDep = Annotated[PaperService, Depends(get_paper_service)]
FeedbackServiceDep = Annotated[FeedbackService, Depends(get_feedback_service)]


@router.get("")
def search_papers(
    *,
    _claims: CurrentClaims,
    papers: PaperServiceDep,
    page: PageDep,
    keyword: Annotated[str | None, Query(alias="q", max_length=100)] = None,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    added_on: Annotated[date | None, Query(alias="addedOn")] = None,
    category_id: Annotated[int | None, Query(alias="categoryId")] = None,
    sort: PaperSort = PaperSort.RELEVANT,
) -> PageResponse[PaperResponse]:
    """Browse or search papers with filters and a sort order."""
    criteria = PaperFilter(
        keyword=keyword,
        date_from=date_from,
        date_to=date_to,
        added_on=added_on,
        category_id=category_id,
    )
    return page_response(papers.search(criteria, sort, page), PaperResponse.from_summary)


@router.get("/{paper_id}")
def get_paper(paper_id: int, claims: CurrentClaims, papers: PaperServiceDep) -> PaperDetailResponse:
    """Show a paper with its summary and your own activity."""
    return PaperDetailResponse.from_detail(papers.detail(paper_id, claims.user_id))


@router.put("/{paper_id}/rating")
def rate_paper(
    paper_id: int, body: RatingRequest, claims: CurrentClaims, feedback: FeedbackServiceDep
) -> MessageResponse:
    """Rate a paper; a new rating replaces the old one."""
    feedback.rate(claims.user_id, paper_id, body.stars, body.review)
    return MessageResponse(message="Rating saved.")


@router.put("/{paper_id}/reaction")
def react_to_paper(
    paper_id: int, body: ReactionRequest, claims: CurrentClaims, feedback: FeedbackServiceDep
) -> MessageResponse:
    """Like or dislike a paper."""
    feedback.react(claims.user_id, paper_id, body.kind)
    return MessageResponse(message="Reaction saved.")


@router.delete("/{paper_id}/rating")
def remove_rating(
    paper_id: int, claims: CurrentClaims, feedback: FeedbackServiceDep
) -> MessageResponse:
    """Take back your rating and review."""
    feedback.remove_rating(claims.user_id, paper_id)
    return MessageResponse(message="Rating removed.")


@router.delete("/{paper_id}/reaction")
def remove_reaction(
    paper_id: int, claims: CurrentClaims, feedback: FeedbackServiceDep
) -> MessageResponse:
    """Take back your like or dislike."""
    feedback.remove_reaction(claims.user_id, paper_id)
    return MessageResponse(message="Reaction removed.")
