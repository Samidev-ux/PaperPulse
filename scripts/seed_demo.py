"""Adds made-up sample papers, so the app can be shown without internet.

Run after scripts.seed:  python -m scripts.seed_demo
Set SCHEDULER_ENABLED=false in .env so the server does not try to fetch.
"""

import logging
from datetime import timedelta

from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.core.config import get_settings
from server.core.database import build_engine, build_session_factory
from server.core.logging_config import configure_logging
from server.domain.enums import CategoryMethod
from server.models import Paper
from server.repositories.category_repository import CategoryRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.source_repository import SourceRepository
from server.sources.registry import ARXIV_SOURCE_NAME

logger = logging.getLogger(__name__)

# title, category, days old, citations
SAMPLES = [
    ("Planning agents that check their own steps", "Artificial Intelligence", 0, 4),
    ("Small language models for text-to-SQL", "NLP", 0, 12),
    ("Retrieval evaluation for long documents", "NLP", 1, 30),
    ("Segmentation from a few labelled images", "Computer Vision", 1, 2),
    ("A warmup-free optimizer for deep networks", "Machine Learning", 2, 18),
    ("Robot grasping under partial view", "Robotics", 3, 0),
    ("Reasoning traces as training data", "Artificial Intelligence", 5, 45),
    ("Object detection on low-power devices", "Computer Vision", 8, 7),
]
ABSTRACT = (
    "This is sample text for demonstrating PaperPulse, not a real paper. "
    "It describes a problem in the area named by the title. "
    "It outlines an approach to that problem. "
    "It reports that the approach was evaluated."
)


def seed_demo_papers(session: Session) -> int:
    """Add the samples that are missing. Needs the sources and categories from scripts.seed."""
    source = SourceRepository(session).find_by_name(ARXIV_SOURCE_NAME)
    if source is None:
        raise RuntimeError("Run 'python -m scripts.seed' first.")
    categories = {item.name: item.id for item in CategoryRepository(session).list_all()}
    papers = PaperRepository(session)
    added = 0
    for number, (title, category, days_old, citations) in enumerate(SAMPLES, start=1):
        external_id = f"demo-{number}"
        if papers.exists(external_id):
            continue
        papers.add(
            Paper(
                external_id=external_id,
                source_id=source.id,
                title=f"[Sample] {title}",
                abstract=ABSTRACT,
                authors=["Demo Author"],
                published_at=utc_now() - timedelta(days=days_old),
                category_id=categories.get(category),
                category_method=CategoryMethod.RULE,
                citation_count=citations,
                paper_url=f"https://example.org/{external_id}",
            )
        )
        added += 1
    session.commit()
    return added


def main() -> None:
    configure_logging()
    session_factory = build_session_factory(build_engine(get_settings().database_url))
    with session_factory() as session:
        logger.info("Added %d sample papers", seed_demo_papers(session))


if __name__ == "__main__":
    main()
