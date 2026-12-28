"""A user's alert settings."""

from server.domain.exceptions import InvalidInputError
from server.models import NotificationPreference
from server.repositories.category_repository import CategoryRepository
from server.repositories.notification_repository import NotificationRepository
from server.services.input_cleaning import unique_non_empty

MAX_KEYWORDS = 20
MAX_KEYWORD_LENGTH = 50


class PreferenceService:
    def __init__(
        self, notifications: NotificationRepository, categories: CategoryRepository
    ) -> None:
        self._notifications = notifications
        self._categories = categories

    def get(self, user_id: int) -> NotificationPreference:
        """The saved settings, or empty ones for a user who has not set any."""
        return self._notifications.find_preference(user_id) or NotificationPreference(
            user_id=user_id, category_ids=[], keywords=[], email_enabled=True
        )

    def update(
        self, user_id: int, category_ids: list[int], keywords: list[str], email_enabled: bool
    ) -> NotificationPreference:
        clean_keywords = unique_non_empty(keywords)
        if len(clean_keywords) > MAX_KEYWORDS:
            raise InvalidInputError(f"At most {MAX_KEYWORDS} keywords.")
        if any(len(keyword) > MAX_KEYWORD_LENGTH for keyword in clean_keywords):
            raise InvalidInputError(f"A keyword is at most {MAX_KEYWORD_LENGTH} characters.")
        known = {category.id for category in self._categories.list_all()}
        unknown = sorted(set(category_ids) - known)
        if unknown:
            raise InvalidInputError(f"Unknown category ID(s): {', '.join(map(str, unknown))}.")

        preference = self.get(user_id)
        preference.category_ids = sorted(set(category_ids))
        preference.keywords = clean_keywords
        preference.email_enabled = email_enabled
        self._notifications.save_preference(preference)
        return preference
