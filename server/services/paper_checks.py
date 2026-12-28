"""Lookups that fail with a domain error, shared by services."""

from server.domain.exceptions import NotFoundError
from server.repositories.paper_repository import PaperRepository


def require_paper(papers: PaperRepository, paper_id: int) -> None:
    if not papers.exists_id(paper_id):
        raise NotFoundError(f"Paper {paper_id} not found.")
