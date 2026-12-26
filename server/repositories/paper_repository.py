from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import ColumnElement, case, func, or_, select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import ReactionKind
from server.domain.paper_stats import PaperStats
from server.models import Paper, Rating, Reaction


@dataclass(frozen=True)
class PaperFilter:
    """What to narrow a paper list by. None means no restriction. Dates are UTC, inclusive."""

    keyword: str | None = None
    date_from: date | None = None
    date_to: date | None = None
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
        if self.category_id is not None:
            found.append(Paper.category_id == self.category_id)
        if self.paper_id is not None:
            found.append(Paper.id == self.paper_id)
        return found


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=UTC)


class PaperRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, external_id: str) -> bool:
        statement = select(Paper.id).where(Paper.external_id == external_id)
        return self._session.scalars(statement).first() is not None

    def add(self, paper: Paper) -> None:
        """Stage a new paper; it is committed with the page's checkpoint."""
        self._session.add(paper)

    def exists_id(self, paper_id: int) -> bool:
        return self._session.get(Paper, paper_id) is not None

    def get_many(self, paper_ids: list[int]) -> dict[int, Paper]:
        statement = select(Paper).where(Paper.id.in_(paper_ids))
        return {paper.id: paper for paper in self._session.scalars(statement)}

    def stats(self, criteria: PaperFilter) -> list[PaperStats]:
        """The ranking numbers of every matching paper."""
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
        statement = (
            select(
                Paper.id,
                Paper.published_at,
                Paper.citation_count,
                func.coalesce(ratings.c.stars_total, 0),
                func.coalesce(ratings.c.ratings, 0),
                func.coalesce(reactions.c.likes, 0),
                func.coalesce(reactions.c.dislikes, 0),
            )
            .outerjoin(ratings, ratings.c.paper_id == Paper.id)
            .outerjoin(reactions, reactions.c.paper_id == Paper.id)
            .where(*criteria.conditions())
        )
        return [PaperStats(*row) for row in self._session.execute(statement)]

    def uncited(self, limit: int) -> list[Paper]:
        statement = (
            select(Paper)
            .where(Paper.citation_count == 0)
            .order_by(Paper.citations_checked_at.asc().nulls_first(), Paper.id)
            .limit(limit)
        )
        return list(self._session.scalars(statement))

    def set_citations(self, paper: Paper, count: int) -> None:
        paper.citation_count = count
        paper.citations_checked_at = utc_now()
        self._session.commit()
