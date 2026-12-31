from datetime import timedelta

from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import PaperSort
from server.domain.pagination import PageRequest
from server.domain.ranking import RelevanceWeights
from server.models import Paper, Rating
from server.repositories.paper_search import PaperFilter, PaperSearch
from server.repositories.ranking import RelevanceScorer

WEIGHTS = RelevanceWeights(rating=0.4, likes=0.2, citations=0.2, recency=0.2)


def add_paper(session: Session, number: int, days_old: int = 0, citations: int = 0) -> None:
    session.add(
        Paper(
            id=number,
            external_id=str(number),
            source_id=1,
            title=f"Paper {number}",
            abstract="An abstract.",
            published_at=utc_now() - timedelta(days=days_old),
            citation_count=citations,
            paper_url="https://arxiv.org/abs/1",
        )
    )


def ranked(session: Session, sort: PaperSort) -> list[int]:
    search = PaperSearch(session, RelevanceScorer(WEIGHTS))
    return [item.paper_id for item in search.find(PaperFilter(), sort, PageRequest()).items]


def test_relevance_weighs_citations_against_age(seeded: Session) -> None:
    add_paper(seeded, 1, days_old=0)
    add_paper(seeded, 2, days_old=10, citations=100)
    add_paper(seeded, 3, days_old=300)
    seeded.commit()

    assert ranked(seeded, PaperSort.RELEVANT) == [2, 1, 3]


def test_many_good_ratings_beat_a_single_one(seeded: Session) -> None:
    add_paper(seeded, 1)
    add_paper(seeded, 2)
    seeded.add(Rating(user_id=1, paper_id=1, stars=5))
    seeded.add_all(Rating(user_id=user, paper_id=2, stars=5) for user in range(2, 12))
    seeded.commit()

    assert ranked(seeded, PaperSort.TOP_RATED) == [2, 1]
