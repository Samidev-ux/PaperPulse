"""Browsing, searching and viewing stored papers."""

from dataclasses import dataclass
from datetime import date

from server.ai.fallback import RuleBasedFallback
from server.domain.enums import PaperSort, ReactionKind, ReadingStatus
from server.domain.exceptions import InvalidInputError, NotFoundError
from server.domain.pagination import Page, PageRequest
from server.domain.paper_stats import PaperStats
from server.models import Paper
from server.repositories.category_repository import CategoryRepository
from server.repositories.feedback_repository import FeedbackRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.paper_search import PaperFilter, PaperSearch
from server.repositories.reading_list_repository import ReadingListRepository

UNCATEGORISED = "Uncategorised"


@dataclass(frozen=True)
class PaperSummary:
    paper: Paper
    category_name: str
    stats: PaperStats


@dataclass(frozen=True)
class PaperDetail:
    summary: PaperSummary
    my_stars: int | None
    my_review: str | None
    my_reaction: ReactionKind | None
    reading_status: ReadingStatus | None

    @property
    def summary_text(self) -> str:
        """The stored summary; papers fetched before summaries existed get the fallback."""
        paper = self.summary.paper
        if paper.ai_summary:
            return paper.ai_summary
        return RuleBasedFallback().summarize(paper.title, paper.abstract).text


class PaperService:
    def __init__(
        self,
        *,
        search: PaperSearch,
        papers: PaperRepository,
        categories: CategoryRepository,
        feedback: FeedbackRepository,
        reading_list: ReadingListRepository,
    ) -> None:
        self._search = search
        self._papers = papers
        self._categories = categories
        self._feedback = feedback
        self._reading_list = reading_list

    def search(
        self, criteria: PaperFilter, sort: PaperSort, request: PageRequest
    ) -> Page[PaperSummary]:
        _check_date_range(criteria.date_from, criteria.date_to)
        page = self._search.find(criteria, sort, request)
        return Page(self._summaries(page.items), page.total, request)

    def detail(self, paper_id: int, user_id: int) -> PaperDetail:
        only_this = PaperFilter(paper_id=paper_id)
        found = self._search.find(only_this, PaperSort.NEWEST, PageRequest()).items
        if not found:
            raise NotFoundError(f"Paper {paper_id} not found.")
        rating = self._feedback.find_rating(user_id, paper_id)
        reaction = self._feedback.find_reaction(user_id, paper_id)
        saved = self._reading_list.find(user_id, paper_id)
        return PaperDetail(
            summary=self._summaries(found)[0],
            my_stars=rating.stars if rating else None,
            my_review=rating.review if rating else None,
            my_reaction=reaction.kind if reaction else None,
            reading_status=saved.status if saved else None,
        )

    def _summaries(self, stats: list[PaperStats]) -> list[PaperSummary]:
        papers = self._papers.get_many([item.paper_id for item in stats])
        names = {category.id: category.name for category in self._categories.list_all()}
        return [
            PaperSummary(
                paper=papers[item.paper_id],
                category_name=names.get(papers[item.paper_id].category_id or 0, UNCATEGORISED),
                stats=item,
            )
            for item in stats
        ]


def _check_date_range(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise InvalidInputError("The 'from' date must not be after the 'to' date.")
