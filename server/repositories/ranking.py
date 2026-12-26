"""Sort orders for paper lists, computed by the database so any number of papers can be paged."""

from datetime import datetime
from typing import Any, NamedTuple

from sqlalchemy import ColumnElement, DateTime, Float, case, cast, func, literal

from server.domain.enums import PaperSort
from server.domain.ranking import (
    NEUTRAL_STARS,
    NEUTRAL_WEIGHT,
    RECENCY_SCALE_DAYS,
    RelevanceWeights,
)
from server.domain.rating_rules import MAX_STARS, MIN_STARS
from server.models import Paper
from server.repositories.sql_functions import age_in_days

Expression = ColumnElement[Any]


class Engagement(NamedTuple):
    """What users did with a paper, as columns of the ranked query."""

    stars_total: Expression
    ratings: Expression
    likes: Expression
    dislikes: Expression


class RelevanceScorer:
    """The "Most relevant" score, from 0 to 1: ratings, likes, citations and recency."""

    def __init__(self, weights: RelevanceWeights) -> None:
        self._weights = weights

    def score(
        self,
        engagement: Engagement,
        max_citations: Expression,
        now: datetime,
    ) -> Expression:
        stars_total, ratings, likes, dislikes = engagement
        rating = (weighted_stars(stars_total, ratings) - MIN_STARS) / (MAX_STARS - MIN_STARS)
        approval = (cast(likes, Float) + 1) / (cast(likes + dislikes, Float) + 2)
        citations = case(
            (max_citations > 0, func.ln(1.0 + Paper.citation_count) / func.ln(1.0 + max_citations)),
            else_=0.0,
        )
        age = age_in_days(literal(now, DateTime(timezone=True)), Paper.published_at)
        recency = 1.0 / (1.0 + age / RECENCY_SCALE_DAYS)
        return (
            self._weights.rating * rating
            + self._weights.likes * approval
            + self._weights.citations * citations
            + self._weights.recency * recency
        )


def weighted_stars(stars_total: Expression, ratings: Expression) -> Expression:
    """Average stars, pulled toward 3 while a paper has only a few ratings."""
    total = cast(stars_total, Float) + NEUTRAL_STARS * NEUTRAL_WEIGHT
    return total / (cast(ratings, Float) + NEUTRAL_WEIGHT)


def primary_order(
    sort: PaperSort,
    *,
    scorer: RelevanceScorer,
    engagement: Engagement,
    max_citations: Expression,
    now: datetime,
) -> list[Expression]:
    """What to sort by first. Ties are always broken newest first by the caller."""
    if sort == PaperSort.NEWEST:
        return []
    if sort == PaperSort.MOST_CITED:
        return [Paper.citation_count.desc()]
    if sort == PaperSort.TOP_RATED:
        stars = weighted_stars(engagement.stars_total, engagement.ratings)
        return [stars.desc(), engagement.ratings.desc()]
    return [scorer.score(engagement, max_citations, now).desc()]
