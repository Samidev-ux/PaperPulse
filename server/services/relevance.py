"""The "Most relevant" score: ratings, likes, citations and recency, from 0 to 1."""

import math
from dataclasses import dataclass
from datetime import datetime

from server.core.clock import as_utc
from server.domain.paper_stats import PaperStats
from server.domain.rating_rules import MAX_STARS, MIN_STARS

NEUTRAL_STARS = 3.0
NEUTRAL_WEIGHT = 5  # ratings needed before a paper's own average outweighs the neutral one
RECENCY_SCALE_DAYS = 30
SECONDS_PER_DAY = 86_400


@dataclass(frozen=True)
class RelevanceWeights:
    rating: float
    likes: float
    citations: float
    recency: float


def weighted_stars(stats: PaperStats) -> float:
    """Average stars, pulled toward 3 while a paper has only a few ratings."""
    total = stats.stars_total + NEUTRAL_STARS * NEUTRAL_WEIGHT
    return total / (stats.ratings + NEUTRAL_WEIGHT)


class RelevanceScorer:
    def __init__(self, weights: RelevanceWeights) -> None:
        self._weights = weights

    def score(self, stats: PaperStats, max_citations: int, now: datetime) -> float:
        rating = (weighted_stars(stats) - MIN_STARS) / (MAX_STARS - MIN_STARS)
        likes = (stats.likes + 1) / (stats.likes + stats.dislikes + 2)
        citations = (
            math.log1p(stats.citations) / math.log1p(max_citations) if max_citations else 0.0
        )
        age_days = max((now - as_utc(stats.published_at)).total_seconds() / SECONDS_PER_DAY, 0)
        recency = 1 / (1 + age_days / RECENCY_SCALE_DAYS)
        return (
            self._weights.rating * rating
            + self._weights.likes * likes
            + self._weights.citations * citations
            + self._weights.recency * recency
        )
