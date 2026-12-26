from sqlalchemy import select, update
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.pagination import Page, PageRequest
from server.models import Notification, NotificationPreference, Paper
from server.repositories.paging import query_page


class NotificationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_preference(self, user_id: int) -> NotificationPreference | None:
        return self._session.get(NotificationPreference, user_id)

    def all_preferences(self) -> list[NotificationPreference]:
        return list(self._session.scalars(select(NotificationPreference)))

    def save_preference(self, preference: NotificationPreference) -> None:
        self._session.add(preference)
        self._session.commit()

    def unchecked_papers(self) -> list[Paper]:
        statement = select(Paper).where(Paper.alerts_checked_at.is_(None)).order_by(Paper.id)
        return list(self._session.scalars(statement))

    def add_alerts(self, alerts: list[Notification], checked: list[Paper]) -> None:
        """Store the alerts and mark their papers checked, in one transaction."""
        self._session.add_all(alerts)
        now = utc_now()
        for paper in checked:
            paper.alerts_checked_at = now
        self._session.commit()

    def pending_email(self) -> dict[int, list[Notification]]:
        statement = (
            select(Notification)
            .where(Notification.email_pending.is_(True))
            .order_by(Notification.id)
        )
        by_user: dict[int, list[Notification]] = {}
        for notification in self._session.scalars(statement):
            by_user.setdefault(notification.user_id, []).append(notification)
        return by_user

    def mark_emailed(self, notifications: list[Notification]) -> None:
        for notification in notifications:
            notification.email_pending = False
        self._session.commit()

    def list_for_user(self, user_id: int, request: PageRequest) -> Page[Notification]:
        statement = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.id.desc())
        )
        return query_page(self._session, statement, request)

    def mark_read(self, user_id: int, notification_ids: list[int]) -> None:
        """Mark the user's own alerts as read; other people's IDs are ignored."""
        self._session.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id.in_(notification_ids),
                Notification.read_at.is_(None),
            )
            .values(read_at=utc_now())
        )
        self._session.commit()
