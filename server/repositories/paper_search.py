"""Finds, filters, ranks and pages papers together with their rating and like counts."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import ColumnElement, Select, case, func, or_, select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import PaperSort, ReactionKind
from server.domain.pagination import Page, PageRequest
from server.domain.paper_stats import PaperStats
from server.models import Paper, Rating, Reaction
from server.repositories.ranking import Engagement, RelevanceScorer, primary_order


@dataclass(frozen=True)
class PaperFilter:
    """What to narrow a paper list by. None means no restriction. Dates are UTC, inclusive."""

    keyword: str | None = None
    date_from: date | None = None  # publication date
    date_to: date | None = None
    added_on: date | None = None  # the day PaperPulse first stored it
    category_id: int | None = None
    paper_id: int | None = None

    def conditions(self) -> list[ColumnElement[bool]]:
        found: list[ColumnElement[bool]] = []
        if self.keyword and self.keyword.strip():
            text = self.keyword.strip().lower()
            found.append(
                or_(
                    func.lower(Paper.title).contains(text, autoescape=True),
                    func.lower(Paper.abstract).contains(text, autoescape=True),
                )
            )
        if self.date_from:
            found.append(Paper.published_at >= _start_of(self.date_from))
        if self.date_to:
            found.append(Paper.published_at < _start_of(self.date_to + timedelta(days=1)))
        if self.added_on:
            found.append(Paper.fetched_at >= _start_of(self.added_on))
            found.append(Paper.fetched_at < _start_of(self.added_on + timedelta(days=1)))
        if self.category_id is not None:
            found.append(Paper.category_id == self.category_id)
        if self.paper_id is not None:
            found.append(Paper.id == self.paper_id)
        return found


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=UTC)


class PaperSearch:
    def __init__(self, session: Session, scorer: RelevanceScorer) -> None:
        self._session = session
        self._scorer = scorer

    def find(
        self, criteria: PaperFilter, sort: PaperSort, request: PageRequest
    ) -> Page[PaperStats]:
        conditions = criteria.conditions()
        total = self._session.scalar(select(func.count(Paper.id)).where(*conditions)) or 0
        statement = self._ranked(conditions, sort).offset(request.offset).limit(request.page_size)
        rows = [PaperStats(*row) for row in self._session.execute(statement)]
        return Page(rows, total, request)

    def _ranked(
        self, conditions: list[ColumnElement[bool]], sort: PaperSort
    ) -> Select[int, datetime, int, Any, Any, Any, Any]:
        ratings = (
            select(
                Rating.paper_id,
                func.sum(Rating.stars).label("stars_total"),
                func.count(Rating.id).label("ratings"),
            )
            .group_by(Rating.paper_id)
            .subquery()
        )

        def count_of(kind: ReactionKind) -> ColumnElement[Any]:
            return func.sum(case((Reaction.kind == kind, 1), else_=0))

        reactions = (
            select(
                Reaction.paper_id,
                count_of(ReactionKind.LIKE).label("likes"),
                count_of(ReactionKind.DISLIKE).label("dislikes"),
            )
            .group_by(Reaction.paper_id)
            .subquery()
        )
        stats = Engagement(
            func.coalesce(ratings.c.stars_total, 0),
            func.coalesce(ratings.c.ratings, 0),
            func.coalesce(reactions.c.likes, 0),
            func.coalesce(reactions.c.dislikes, 0),
        )
        highest_cited = select(func.max(Paper.citation_count)).where(*conditions).scalar_subquery()
        order = primary_order(
            sort,
            scorer=self._scorer,
            engagement=stats,
            max_citations=highest_cited.correlate(None),
            now=utc_now(),
        )
        return (
            select(Paper.id, Paper.published_at, Paper.citation_count, *stats)
            .outerjoin(ratings, ratings.c.paper_id == Paper.id)
            .outerjoin(reactions, reactions.c.paper_id == Paper.id)
            .where(*conditions)
            .order_by(*order, Paper.published_at.desc(), Paper.id.desc())
        )
