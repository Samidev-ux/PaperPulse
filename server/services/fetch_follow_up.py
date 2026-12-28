"""What happens after new papers are in: update older ones, then send alerts."""

from sqlalchemy.orm import Session

from server.ai.base import IAIService
from server.core.config import Settings
from server.notifications.factory import build_notification_service
from server.repositories.category_repository import CategoryRepository
from server.repositories.paper_repository import PaperRepository
from server.services.citation_enricher import CitationEnricher
from server.services.citation_refresher import CitationRefresher
from server.services.lock_heartbeat import LockHeartbeat
from server.services.paper_classifier import PaperClassifier
from server.services.summary_refresher import SummaryRefresher


class FetchFollowUp:
    def __init__(
        self, session: Session, settings: Settings, citations: CitationEnricher, ai: IAIService
    ) -> None:
        self._session = session
        self._settings = settings
        self._citations = citations
        self._ai = ai

    def refresh_stored_papers(self, beat: LockHeartbeat) -> None:
        papers = PaperRepository(self._session)
        CitationRefresher(papers, self._citations).refresh(self._settings.citation_refresh_per_run)
        if self._settings.hf_api_token:
            classifier = PaperClassifier(CategoryRepository(self._session).list_all(), self._ai)
            SummaryRefresher(papers, classifier, self._ai).refresh(
                self._settings.summary_refresh_per_run, beat.check
            )

    def send_alerts(self, rejected_sources: set[str]) -> None:
        notifier = build_notification_service(self._session, self._settings)
        for name in sorted(rejected_sources):
            notifier.notify_admins(f"{name} rejected its API key. Update it under sources.")
        notifier.notify_new_papers()
        notifier.send_pending_email()
