"""Ratings and likes. A user has one of each per paper; a new one replaces the old."""

from server.core.clock import utc_now
from server.domain.enums import ReactionKind
from server.domain.exceptions import InvalidInputError
from server.domain.rating_rules import MAX_STARS, MIN_STARS, REVIEW_MAX_LENGTH
from server.models import Rating, Reaction
from server.repositories.feedback_repository import FeedbackRepository
from server.repositories.paper_repository import PaperRepository
from server.services.paper_checks import require_paper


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
        require_paper(self._papers, paper_id)

        rating = self._feedback.find_rating(user_id, paper_id) or Rating(
            user_id=user_id, paper_id=paper_id
        )
        rating.stars, rating.review, rating.rated_at = stars, text, utc_now()
        self._feedback.save(rating)

    def react(self, user_id: int, paper_id: int, kind: ReactionKind) -> None:
        require_paper(self._papers, paper_id)
        reaction = self._feedback.find_reaction(user_id, paper_id) or Reaction(
            user_id=user_id, paper_id=paper_id
        )
        reaction.kind = kind
        self._feedback.save(reaction)

    # Removing something that is not there succeeds, so a repeated click is harmless.

    def remove_rating(self, user_id: int, paper_id: int) -> None:
        require_paper(self._papers, paper_id)
        rating = self._feedback.find_rating(user_id, paper_id)
        if rating:
            self._feedback.delete(rating)

    def remove_reaction(self, user_id: int, paper_id: int) -> None:
        require_paper(self._papers, paper_id)
        reaction = self._feedback.find_reaction(user_id, paper_id)
        if reaction:
            self._feedback.delete(reaction)
