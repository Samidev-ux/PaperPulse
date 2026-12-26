"""Browsing, searching and viewing stored papers."""

from dataclasses import dataclass
from datetime import date

from server.ai.fallback import RuleBasedFallback
from server.core.clock import as_utc, utc_now
from server.domain.enums import PaperSort, ReactionKind, ReadingStatus
from server.domain.exceptions import InvalidInputError, NotFoundError
from server.domain.pagination import Page, PageRequest, paginate
from server.domain.paper_stats import PaperStats
from server.models import Paper
from server.repositories.category_repository import CategoryRepository
from server.repositories.feedback_repository import FeedbackRepository
from server.repositories.paper_repository import PaperFilter, PaperRepository
from server.repositories.reading_list_repository import ReadingListRepository
from server.services.relevance import RelevanceScorer, weighted_stars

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
        return paper.ai_summary or RuleBasedFallback().summarize(paper.title, paper.abstract)


class PaperService:
    def __init__(
        self,
        *,
        papers: PaperRepository,
        categories: CategoryRepository,
        feedback: FeedbackRepository,
        reading_list: ReadingListRepository,
        scorer: RelevanceScorer,
    ) -> None:
        self._papers = papers
        self._categories = categories
        self._feedback = feedback
        self._reading_list = reading_list
        self._scorer = scorer

    def search(
        self, criteria: PaperFilter, sort: PaperSort, request: PageRequest
    ) -> Page[PaperSummary]:
        _check_date_range(criteria.date_from, criteria.date_to)
        # shortcut: ranks every match in memory; move scoring into SQL past ~50k papers.
        ranked = self._rank(self._papers.stats(criteria), sort)
        page = paginate(ranked, request)
        return Page(self._summaries(page.items), page.total, request)

    def detail(self, paper_id: int, user_id: int) -> PaperDetail:
        stats = self._papers.stats(PaperFilter(paper_id=paper_id))
        if not stats:
            raise NotFoundError(f"Paper {paper_id} not found.")
        rating = self._feedback.find_rating(user_id, paper_id)
        reaction = self._feedback.find_reaction(user_id, paper_id)
        saved = self._reading_list.find(user_id, paper_id)
        return PaperDetail(
            summary=self._summaries(stats)[0],
            my_stars=rating.stars if rating else None,
            my_review=rating.review if rating else None,
            my_reaction=reaction.kind if reaction else None,
            reading_status=saved.status if saved else None,
        )

    def _rank(self, stats: list[PaperStats], sort: PaperSort) -> list[PaperStats]:
        newest_first = sorted(
            stats, key=lambda item: (as_utc(item.published_at), item.paper_id), reverse=True
        )
        if sort == PaperSort.NEWEST:
            return newest_first
        if sort == PaperSort.MOST_CITED:
            return sorted(newest_first, key=lambda item: item.citations, reverse=True)
        if sort == PaperSort.TOP_RATED:
            return sorted(
                newest_first,
                key=lambda item: (weighted_stars(item), item.ratings),
                reverse=True,
            )
        now = utc_now()
        max_citations = max((item.citations for item in stats), default=0)
        return sorted(
            newest_first,
            key=lambda item: self._scorer.score(item, max_citations, now),
            reverse=True,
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
