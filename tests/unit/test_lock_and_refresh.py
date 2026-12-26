import time
from datetime import timedelta

from sqlalchemy.orm import Session, sessionmaker

from server.ai.base import IAIService, Summary
from server.core.clock import utc_now
from server.domain.enums import CategoryMethod, FetchTrigger
from server.models import Paper
from server.repositories.category_repository import CategoryRepository
from server.repositories.fetch_lock_repository import FetchLockRepository
from server.repositories.paper_repository import PaperRepository
from server.services.lock_heartbeat import LockHeartbeat
from server.services.paper_classifier import PaperClassifier
from server.services.summary_refresher import SummaryRefresher


class WorkingAI(IAIService):
    def summarize(self, title: str, abstract: str) -> Summary:
        return Summary("Better summary.", by_ai=True)

    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        return "NLP"


def test_a_running_fetch_keeps_its_lock(session: Session) -> None:
    lifetime = timedelta(seconds=1.5)
    lock = FetchLockRepository(session)
    token = lock.acquire(FetchTrigger.ADMIN, lifetime)
    assert token

    with LockHeartbeat(sessionmaker(bind=session.get_bind()), token, lifetime) as beat:
        time.sleep(2.5)  # longer than the lifetime
        assert lock.acquire(FetchTrigger.SCHEDULER, lifetime) is None
        beat.check()


def test_rule_summaries_are_redone_when_ai_is_available(seeded: Session) -> None:
    paper = Paper(
        external_id="1",
        source_id=1,
        title="Untitled",
        abstract="An abstract.",
        published_at=utc_now(),
        paper_url="https://arxiv.org/abs/1",
        ai_summary="An abstract.",
    )
    seeded.add(paper)
    seeded.commit()
    ai = WorkingAI()
    classifier = PaperClassifier(CategoryRepository(seeded).list_all(), ai)
    refresher = SummaryRefresher(PaperRepository(seeded), classifier, ai)

    refresher.refresh(10, lambda: None)

    assert (paper.ai_summary, paper.summary_by_ai) == ("Better summary.", True)
    assert paper.category_method == CategoryMethod.AI
    assert PaperRepository(seeded).awaiting_ai_summary(10) == []
