from sqlalchemy import select
from sqlalchemy.orm import Session

from server.ai.base import Summary
from server.core.clock import utc_now
from server.domain.category_decision import CategoryDecision
from server.models import Paper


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

    def least_recently_cited(self, limit: int) -> list[Paper]:
        statement = (
            select(Paper)
            .order_by(Paper.citations_checked_at.asc().nulls_first(), Paper.id)
            .limit(limit)
        )
        return list(self._session.scalars(statement))

    def set_citations(self, papers: list[Paper], counts: dict[str, int]) -> None:
        """Record a lookup. A paper the source does not know keeps its count."""
        now = utc_now()
        for paper in papers:
            paper.citation_count = counts.get(paper.external_id, paper.citation_count)
            paper.citations_checked_at = now
        self._session.commit()

    def awaiting_ai_summary(self, limit: int) -> list[Paper]:
        statement = (
            select(Paper)
            .where(Paper.summary_by_ai.is_(False))
            .order_by(Paper.summary_tried_at.asc().nulls_first(), Paper.id.desc())
            .limit(limit)
        )
        return list(self._session.scalars(statement))

    def record_summary_attempt(
        self, paper: Paper, summary: Summary, decision: CategoryDecision | None
    ) -> None:
        paper.summary_tried_at = utc_now()
        if summary.by_ai:
            paper.ai_summary, paper.summary_by_ai = summary.text, True
        if decision and decision.category_id:
            paper.category_id, paper.category_method = decision.category_id, decision.method
        self._session.commit()
