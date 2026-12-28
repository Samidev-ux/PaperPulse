"""Registration and login."""

from dataclasses import dataclass
from datetime import timedelta

from server.core.clock import as_utc, utc_now
from server.core.security import TokenClaims, TokenService, hash_password, verify_password
from server.domain.enums import Role
from server.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidInputError,
    TooManyAttemptsError,
)
from server.domain.user_rules import (
    PASSWORD_RULE,
    USERNAME_RULE,
    is_strong_password,
    is_valid_username,
)
from server.models import User
from server.repositories.user_repository import UserRepository


@dataclass(frozen=True)
class LockoutPolicy:
    attempt_limit: int = 5
    duration: timedelta = timedelta(minutes=15)


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        tokens: TokenService,
        lockout: LockoutPolicy = LockoutPolicy(),
    ) -> None:
        self._users = users
        self._tokens = tokens
        self._lockout = lockout

    def register(self, username: str, email: str, password: str, role: Role = Role.USER) -> User:
        if not is_valid_username(username):
            raise InvalidInputError(USERNAME_RULE)
        if not is_strong_password(password):
            raise InvalidInputError(PASSWORD_RULE)
        if self._users.find_by_username(username):
            raise ConflictError("This username is already taken.")
        if self._users.find_by_email(email):
            raise ConflictError("An account with this email already exists.")

        user = User(
            username=username,
            email=email.lower(),
            password_hash=hash_password(password),
            role=role,
        )
        return self._users.add(user)

    def login(self, email: str, password: str) -> tuple[str, User]:
        user = self._users.find_by_email(email)
        if user is None:
            raise AuthenticationError("Incorrect email or password.")
        self._check_password(user, password)
        token = self._tokens.issue(TokenClaims(user_id=user.id, role=user.role))
        return token, user

    def _check_password(self, user: User, password: str) -> None:
        """Lock the account for a while after too many wrong passwords in a row."""
        if user.locked_until:
            if utc_now() < as_utc(user.locked_until):
                raise TooManyAttemptsError("Too many wrong passwords. Try again later.")
            self._reset_attempts(user)

        attempts = self._users.count_login_attempt(user)
        within_limit = attempts <= self._lockout.attempt_limit
        if within_limit and verify_password(password, user.password_hash):
            self._reset_attempts(user)
            return
        if attempts >= self._lockout.attempt_limit:
            user.locked_until = utc_now() + self._lockout.duration
            self._users.save(user)
        raise AuthenticationError("Incorrect email or password.")

    def _reset_attempts(self, user: User) -> None:
        user.login_attempts, user.locked_until = 0, None
        self._users.save(user)

    def is_email_verified(self, user_id: int) -> bool:
        user = self._users.get(user_id)
        return user is not None and user.email_verified
