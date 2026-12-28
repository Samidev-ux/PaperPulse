"""Proves a user owns their email address before alerts are sent to it."""

import secrets
from datetime import timedelta

from server.core.clock import as_utc, utc_now
from server.core.security import hash_password, verify_password
from server.domain.exceptions import (
    ConflictError,
    DeliveryError,
    InvalidInputError,
    NotFoundError,
)
from server.models import User
from server.notifications.mailer import Mailer
from server.repositories.user_repository import UserRepository

CODE_DIGITS = 6
CODE_LIFETIME = timedelta(minutes=15)
RESEND_WAIT = timedelta(minutes=1)
MAX_ATTEMPTS = 5


class EmailVerificationService:
    def __init__(self, users: UserRepository, mailer: Mailer) -> None:
        self._users = users
        self._mailer = mailer

    def send_code(self, user_id: int) -> None:
        user = self._user(user_id)
        if user.email_verified:
            raise ConflictError("Your email is already verified.")
        if _sent_recently(user):
            raise ConflictError("A code was just sent. Please wait a minute.")

        code = f"{secrets.randbelow(10**CODE_DIGITS):0{CODE_DIGITS}d}"
        body = (
            f"Your PaperPulse verification code is {code}. "
            f"It expires in {CODE_LIFETIME.seconds // 60} minutes."
        )
        if not self._mailer.send(user.email, "PaperPulse: verify your email", body):
            raise DeliveryError("The email could not be sent. Try again later.")
        user.email_code_hash = hash_password(code)
        user.email_code_expires_at = utc_now() + CODE_LIFETIME
        user.email_code_attempts = 0
        self._users.save(user)

    def verify(self, user_id: int, code: str) -> None:
        user = self._user(user_id)
        if not _has_usable_code(user):
            raise InvalidInputError("There is no valid code. Request a new one.")
        user.email_code_attempts += 1
        self._users.save(user)
        if not verify_password(code.strip(), user.email_code_hash or ""):
            raise InvalidInputError("That code is not correct.")
        user.email_verified = True
        user.email_code_hash = None
        user.email_code_expires_at = None
        self._users.save(user)

    def _user(self, user_id: int) -> User:
        user = self._users.get(user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user


def _sent_recently(user: User) -> bool:
    if user.email_code_expires_at is None:
        return False
    sent_at = as_utc(user.email_code_expires_at) - CODE_LIFETIME
    return utc_now() < sent_at + RESEND_WAIT


def _has_usable_code(user: User) -> bool:
    return (
        user.email_code_hash is not None
        and user.email_code_expires_at is not None
        and utc_now() < as_utc(user.email_code_expires_at)
        and user.email_code_attempts < MAX_ATTEMPTS
    )
