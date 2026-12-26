"""Sends plain-text email over SMTP."""

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    sender: str
    timeout_seconds: float
    username: str = ""
    password: str = ""
    starttls: bool = False


class Mailer:
    def __init__(self, settings: SmtpSettings) -> None:
        self._settings = settings

    def send(self, recipient: str, subject: str, body: str) -> bool:
        """Returns False if the message could not be handed to the mail server."""
        email = EmailMessage()
        email["Subject"] = subject
        email["From"] = self._settings.sender
        email["To"] = recipient
        email.set_content(body)
        accepted = False
        try:
            with smtplib.SMTP(
                self._settings.host, self._settings.port, timeout=self._settings.timeout_seconds
            ) as server:
                if self._settings.starttls:
                    server.starttls(context=ssl.create_default_context())
                if self._settings.username:
                    server.login(self._settings.username, self._settings.password)
                server.send_message(email)
                accepted = True
        except (OSError, smtplib.SMTPException) as error:
            logger.warning("SMTP error: %s", error)
        # An error while saying goodbye must not cause the same email to be sent again.
        return accepted
