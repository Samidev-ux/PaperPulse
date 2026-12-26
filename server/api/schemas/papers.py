from datetime import datetime

from server.api.schemas.base import ApiModel
from server.domain.enums import ReactionKind, ReadingStatus
from server.models import Paper, ReadingItem
from server.services.paper_service import PaperDetail, PaperSummary


class PaperResponse(ApiModel):
    paper_id: int
    title: str
    category: str
    published_at: datetime
    citation_count: int
    average_stars: float | None
    rating_count: int
    likes: int
    dislikes: int

    @classmethod
    def from_summary(cls, summary: PaperSummary) -> "PaperResponse":
        paper, stats = summary.paper, summary.stats
        return cls(
            paper_id=paper.id,
            title=paper.title,
            category=summary.category_name,
            published_at=paper.published_at,
            citation_count=paper.citation_count,
            average_stars=round(stats.stars_total / stats.ratings, 1) if stats.ratings else None,
            rating_count=stats.ratings,
            likes=stats.likes,
            dislikes=stats.dislikes,
        )


class PaperDetailResponse(PaperResponse):
    authors: list[str]
    abstract: str
    summary: str
    paper_url: str
    my_stars: int | None
    my_review: str | None
    my_reaction: ReactionKind | None
    reading_status: ReadingStatus | None

    @classmethod
    def from_detail(cls, detail: PaperDetail) -> "PaperDetailResponse":
        paper = detail.summary.paper
        return cls(
            **PaperResponse.from_summary(detail.summary).model_dump(),
            authors=paper.authors,
            abstract=paper.abstract,
            summary=detail.summary_text,
            paper_url=paper.paper_url,
            my_stars=detail.my_stars,
            my_review=detail.my_review,
            my_reaction=detail.my_reaction,
            reading_status=detail.reading_status,
        )


class RatingRequest(ApiModel):
    stars: int
    review: str | None = None


class ReactionRequest(ApiModel):
    kind: ReactionKind


class SavePaperRequest(ApiModel):
    paper_id: int


class StatusRequest(ApiModel):
    status: ReadingStatus


class ReadingItemResponse(ApiModel):
    paper_id: int
    title: str
    status: ReadingStatus
    saved_at: datetime

    @classmethod
    def from_row(cls, row: tuple[ReadingItem, Paper]) -> "ReadingItemResponse":
        item, paper = row
        return cls(paper_id=paper.id, title=paper.title, status=item.status, saved_at=item.saved_at)
