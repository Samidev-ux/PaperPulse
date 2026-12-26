"""What "Most relevant" and "Top rated" are made of."""

from dataclasses import dataclass

NEUTRAL_STARS = 3.0
NEUTRAL_WEIGHT = 5  # ratings needed before a paper's own average outweighs the neutral one
RECENCY_SCALE_DAYS = 30.0


@dataclass(frozen=True)
class RelevanceWeights:
    rating: float
    likes: float
    citations: float
    recency: float
