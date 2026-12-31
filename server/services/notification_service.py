"""Turns new papers into alerts and delivers them."""

from server.domain.enums import Role
from server.models import Notification, NotificationPreference, Paper
from server.models.notification import MESSAGE_MAX_LENGTH
from server.notifications.channels import INotificationChannel
from server.repositories.notification_repository import NotificationRepository
from server.repositories.user_repository import UserRepository
from server.services.category_engine import contains_whole_word


class NotificationService:
    def __init__(
        self,
        *,
        notifications: NotificationRepository,
        users: UserRepository,
        console: INotificationChannel,
        email: INotificationChannel,
    ) -> None:
        self._notifications = notifications
        self._users = users
        self._console = console
        self._email = email

    def notify_new_papers(self) -> None:
        """Create at most one alert per user for every paper not yet checked."""
        preferences = self._notifications.all_preferences()
        papers = self._notifications.unchecked_papers()
        alerts: list[Notification] = []
        for preference in preferences:
            user = self._users.get(preference.user_id)
            if user is None:
                continue
            # An unverified address gets no email, only the alert in the client.
            by_email = preference.email_enabled and user.email_verified
            mine = [
                _alert(user.id, paper, reason, by_email)
                for paper in papers
                if (reason := _match_reason(preference, paper))
            ]
            if mine:
                self._console.send(user, [alert.message for alert in mine])
            alerts.extend(mine)
        self._notifications.add_alerts(alerts, papers)

    def notify_admins(self, message: str) -> None:
        alerts = [
            Notification(user_id=admin.id, message=message, email_pending=admin.email_verified)
            for admin in self._users.list_by_role(Role.ADMIN)
        ]
        self._notifications.add_alerts(alerts, [])

    def send_pending_email(self) -> None:
        """Send one digest per user. Whatever fails stays pending for the next run."""
        for user_id, pending in self._notifications.pending_email().items():
            user = self._users.get(user_id)
            if user and self._email.send(user, [item.message for item in pending]):
                self._notifications.mark_emailed(pending)


def _match_reason(preference: NotificationPreference, paper: Paper) -> str | None:
    text = f"{paper.title} {paper.abstract}"
    keywords = [word for word in preference.keywords if contains_whole_word(text, word)]
    if keywords:
        return f"keyword {', '.join(keywords)}"
    return "followed category" if paper.category_id in preference.category_ids else None


def _alert(user_id: int, paper: Paper, reason: str, by_email: bool) -> Notification:
    return Notification(
        user_id=user_id,
        paper_id=paper.id,
        message=f"[{reason}] {paper.title}"[:MESSAGE_MAX_LENGTH],
        email_pending=by_email,
    )
