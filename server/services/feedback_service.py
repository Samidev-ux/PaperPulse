"""Ratings and likes. A user has one of each per paper; a new one replaces the old."""

from server.core.clock import utc_now
from server.domain.enums import ReactionKind
from server.domain.exceptions import InvalidInputError, NotFoundError
from server.models import Rating, Reaction
from server.models.feedback import REVIEW_MAX_LENGTH
from server.repositories.feedback_repository import FeedbackRepository
from server.repositories.paper_repository import PaperRepository
from server.services.relevance import MAX_STARS, MIN_STARS


class FeedbackService:
    def __init__(self, feedback: FeedbackRepository, papers: PaperRepository) -> None:
        self._feedback = feedback
        self._papers = papers

    def rate(self, user_id: int, paper_id: int, stars: int, review: str | None) -> None:
        if not MIN_STARS <= stars <= MAX_STARS:
            raise InvalidInputError(f"Stars must be from {MIN_STARS} to {MAX_STARS}.")
        text = (review or "").strip() or None
        if text and len(text) > REVIEW_MAX_LENGTH:
            raise InvalidInputError(f"A review is at most {REVIEW_MAX_LENGTH} characters.")
        self._require_paper(paper_id)

        rating = self._feedback.find_rating(user_id, paper_id) or Rating(
            user_id=user_id, paper_id=paper_id
        )
        rating.stars, rating.review, rating.rated_at = stars, text, utc_now()
        self._feedback.save(rating)

    def react(self, user_id: int, paper_id: int, kind: ReactionKind) -> None:
        self._require_paper(paper_id)
        reaction = self._feedback.find_reaction(user_id, paper_id) or Reaction(
            user_id=user_id, paper_id=paper_id
        )
        reaction.kind = kind
        self._feedback.save(reaction)

    def _require_paper(self, paper_id: int) -> None:
        if not self._papers.exists_id(paper_id):
            raise NotFoundError(f"Paper {paper_id} not found.")
