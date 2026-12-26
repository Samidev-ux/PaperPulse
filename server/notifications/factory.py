"""Wires a NotificationService to a database session."""

from sqlalchemy.orm import Session

from server.core.config import Settings
from server.notifications.channels import ConsoleChannel, EmailChannel
from server.repositories.notification_repository import NotificationRepository
from server.repositories.user_repository import UserRepository
from server.services.notification_service import NotificationService


def build_notification_service(session: Session, settings: Settings) -> NotificationService:
    return NotificationService(
        notifications=NotificationRepository(session),
        users=UserRepository(session),
        console=ConsoleChannel(),
        email=EmailChannel(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_sender,
            settings.smtp_timeout_seconds,
        ),
    )
