from datetime import UTC, datetime, timedelta

from server.domain.paper_stats import PaperStats
from server.services.relevance import (
    RelevanceScorer,
    RelevanceWeights,
    weighted_stars,
)

NOW = datetime(2026, 12, 24, tzinfo=UTC)
SCORER = RelevanceScorer(RelevanceWeights(rating=0.4, likes=0.2, citations=0.2, recency=0.2))


def test_score_of_a_new_unrated_paper() -> None:
    stats = PaperStats(paper_id=1, published_at=NOW)
    # 0.4 * 0.5 (neutral rating) + 0.2 * 0.5 (no likes) + 0 citations + 0.2 * 1 (today)
    assert SCORER.score(stats, max_citations=0, now=NOW) == 0.5


def test_one_top_rating_counts_less_than_many() -> None:
    one = PaperStats(paper_id=1, published_at=NOW, stars_total=5, ratings=1)
    many = PaperStats(paper_id=2, published_at=NOW, stars_total=90, ratings=20)
    assert weighted_stars(one) < weighted_stars(many)


def test_older_papers_score_lower() -> None:
    old = PaperStats(paper_id=1, published_at=NOW - timedelta(days=30))
    new = PaperStats(paper_id=2, published_at=NOW)
    assert SCORER.score(old, 0, NOW) < SCORER.score(new, 0, NOW)
