import smtplib

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.models import Notification, Paper, User
from server.notifications.channels import ConsoleChannel, EmailChannel, INotificationChannel
from server.notifications.mailer import Mailer, SmtpSettings
from server.repositories.category_repository import CategoryRepository
from server.repositories.notification_repository import NotificationRepository
from server.repositories.user_repository import UserRepository
from server.services.notification_service import NotificationService
from server.services.preference_service import PreferenceService


class FakeEmail(INotificationChannel):
    def __init__(self, works: bool) -> None:
        self.works = works
        self.sent: list[list[str]] = []

    def send(self, user: User, messages: list[str]) -> bool:
        if self.works:
            self.sent.append(messages)
        return self.works


def service(session: Session, email: INotificationChannel) -> NotificationService:
    return NotificationService(
        notifications=NotificationRepository(session),
        users=UserRepository(session),
        console=ConsoleChannel(),
        email=email,
    )


def follow(session: Session, keywords: list[str], category_ids: list[int]) -> None:
    user = UserRepository(session).find_by_username("sami")
    assert user
    preferences = PreferenceService(NotificationRepository(session), CategoryRepository(session))
    preferences.update(user.id, category_ids, keywords, email_enabled=True)


def add_paper(session: Session, title: str, category_id: int | None = None) -> None:
    session.add(
        Paper(
            external_id=title,
            source_id=1,
            title=title,
            abstract="An abstract.",
            published_at=utc_now(),
            category_id=category_id,
            paper_url="https://arxiv.org/abs/1",
        )
    )
    session.commit()


def alerts(session: Session) -> list[Notification]:
    return list(session.scalars(select(Notification)))


def test_several_matches_give_one_alert_per_paper(seeded: Session) -> None:
    follow(seeded, keywords=["RAG", "agents"], category_ids=[1])
    add_paper(seeded, "RAG agents", category_id=1)
    add_paper(seeded, "Cloud storage")
    notifier = service(seeded, FakeEmail(works=True))

    notifier.notify_new_papers()
    notifier.notify_new_papers()

    assert [alert.message for alert in alerts(seeded)] == ["[keyword RAG, agents] RAG agents"]


def test_failed_email_is_kept_and_sent_on_the_next_run(seeded: Session) -> None:
    follow(seeded, keywords=["RAG"], category_ids=[])
    add_paper(seeded, "RAG")
    email = FakeEmail(works=False)
    notifier = service(seeded, email)
    notifier.notify_new_papers()
    notifier.send_pending_email()
    assert alerts(seeded)[0].email_pending

    email.works = True
    notifier.send_pending_email()
    notifier.send_pending_email()

    assert len(email.sent) == 1
    assert not alerts(seeded)[0].email_pending


def test_user_without_preferences_gets_nothing(seeded: Session) -> None:
    add_paper(seeded, "RAG")
    service(seeded, FakeEmail(works=True)).notify_new_papers()
    assert alerts(seeded) == []


def test_unreachable_mail_server_is_reported_not_raised() -> None:
    settings = SmtpSettings("127.0.0.1", 9, "a@example.com", timeout_seconds=1)
    channel = EmailChannel(Mailer(settings))
    assert channel.send(User(username="u", email="u@example.com"), ["hello"]) is False


def test_a_failed_goodbye_does_not_resend(monkeypatch: pytest.MonkeyPatch) -> None:
    class RudeServer(smtplib.SMTP):
        def __init__(self, *_args: object, **_options: object) -> None:
            pass

        def send_message(self, *_args: object, **_options: object) -> dict[str, tuple[int, bytes]]:
            return {}

        def __exit__(self, *_args: object) -> None:
            raise smtplib.SMTPResponseException(250, "no 221")

    monkeypatch.setattr(smtplib, "SMTP", RudeServer)
    mailer = Mailer(SmtpSettings("host", 25, "a@example.com", timeout_seconds=1))

    assert mailer.send("u@example.com", "subject", "body") is True
