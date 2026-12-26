"""Wires a NotificationService to a database session."""

from sqlalchemy.orm import Session

from server.core.config import Settings
from server.notifications.channels import ConsoleChannel, EmailChannel
from server.notifications.mailer import Mailer, SmtpSettings
from server.repositories.notification_repository import NotificationRepository
from server.repositories.user_repository import UserRepository
from server.services.notification_service import NotificationService


def build_mailer(settings: Settings) -> Mailer:
    return Mailer(
        SmtpSettings(
            host=settings.smtp_host,
            port=settings.smtp_port,
            sender=settings.smtp_sender,
            timeout_seconds=settings.smtp_timeout_seconds,
            username=settings.smtp_username,
            password=settings.smtp_password,
            starttls=settings.smtp_starttls,
        )
    )


def build_notification_service(session: Session, settings: Settings) -> NotificationService:
    return NotificationService(
        notifications=NotificationRepository(session),
        users=UserRepository(session),
        console=ConsoleChannel(),
        email=EmailChannel(build_mailer(settings)),
    )
