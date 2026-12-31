"""Ways of delivering alerts that are already stored."""

import logging
from abc import ABC, abstractmethod

from server.models import User
from server.notifications.mailer import Mailer

logger = logging.getLogger(__name__)

MAX_LINES_PER_MESSAGE = 50


class INotificationChannel(ABC):
    @abstractmethod
    def send(self, user: User, messages: list[str]) -> bool:
        """Deliver the messages. False means try again on a later run."""


class ConsoleChannel(INotificationChannel):
    """Writes to the server log. Users read the same alerts in the client."""

    def send(self, user: User, messages: list[str]) -> bool:
        logger.info("%d new alert(s) for %s", len(messages), user.username)
        return True


class EmailChannel(INotificationChannel):
    """Sends one digest email per user."""

    def __init__(self, mailer: Mailer) -> None:
        self._mailer = mailer

    def send(self, user: User, messages: list[str]) -> bool:
        lines = [f"- {message}" for message in messages[:MAX_LINES_PER_MESSAGE]]
        if len(messages) > MAX_LINES_PER_MESSAGE:
            lines.append(f"...and {len(messages) - MAX_LINES_PER_MESSAGE} more in PaperPulse.")
        subject = f"PaperPulse: {len(messages)} new alert(s)"
        return self._mailer.send(user.email, subject, "\n".join(lines))
