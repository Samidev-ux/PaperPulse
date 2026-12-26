"""Ways of delivering alerts that are already stored."""

import logging
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage

from server.models import User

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

    def __init__(self, host: str, port: int, sender: str, timeout_seconds: float) -> None:
        self._host = host
        self._port = port
        self._sender = sender
        self._timeout_seconds = timeout_seconds

    def send(self, user: User, messages: list[str]) -> bool:
        email = EmailMessage()
        email["Subject"] = f"PaperPulse: {len(messages)} new alert(s)"
        email["From"] = self._sender
        email["To"] = user.email
        lines = [f"- {message}" for message in messages[:MAX_LINES_PER_MESSAGE]]
        if len(messages) > MAX_LINES_PER_MESSAGE:
            lines.append(f"...and {len(messages) - MAX_LINES_PER_MESSAGE} more in PaperPulse.")
        email.set_content("\n".join(lines))
        try:
            with smtplib.SMTP(self._host, self._port, timeout=self._timeout_seconds) as server:
                server.send_message(email)
        except (OSError, smtplib.SMTPException) as error:
            logger.warning("Email to %s failed, will retry: %s", user.username, error)
            return False
        return True
