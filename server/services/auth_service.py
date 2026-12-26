"""Registration and login."""

from server.core.security import TokenClaims, TokenService, hash_password, verify_password
from server.domain.enums import Role
from server.domain.exceptions import AuthenticationError, ConflictError, InvalidInputError
from server.domain.user_rules import (
    PASSWORD_RULE,
    USERNAME_RULE,
    is_strong_password,
    is_valid_username,
)
from server.models import User
from server.repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, users: UserRepository, tokens: TokenService) -> None:
        self._users = users
        self._tokens = tokens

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
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Incorrect email or password.")
        token = self._tokens.issue(TokenClaims(user_id=user.id, role=user.role))
        return token, user

    def is_email_verified(self, user_id: int) -> bool:
        user = self._users.get(user_id)
        return user is not None and user.email_verified
