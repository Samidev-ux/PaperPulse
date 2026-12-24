"""Password hashing and JWT tokens."""

from dataclasses import dataclass
from datetime import timedelta

import bcrypt
import jwt

from server.core.clock import utc_now
from server.domain.enums import Role
from server.domain.exceptions import AuthenticationError

_ENCODING = "utf-8"
_CLAIM_SUBJECT = "sub"
_CLAIM_ROLE = "role"
_CLAIM_EXPIRES = "exp"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(_ENCODING), bcrypt.gensalt()).decode(_ENCODING)


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(_ENCODING), password_hash.encode(_ENCODING))


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    role: Role


class TokenService:
    """Issues and verifies signed access tokens."""

    def __init__(self, secret: str, algorithm: str, expiry_minutes: int) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._expiry = timedelta(minutes=expiry_minutes)

    def issue(self, claims: TokenClaims) -> str:
        payload = {
            _CLAIM_SUBJECT: str(claims.user_id),
            _CLAIM_ROLE: claims.role.value,
            _CLAIM_EXPIRES: utc_now() + self._expiry,
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def verify(self, token: str) -> TokenClaims:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            return TokenClaims(
                user_id=int(payload[_CLAIM_SUBJECT]), role=Role(payload[_CLAIM_ROLE])
            )
        except jwt.ExpiredSignatureError as error:
            raise AuthenticationError("Session expired. Please log in again.") from error
        except (jwt.InvalidTokenError, KeyError, ValueError) as error:
            raise AuthenticationError("Invalid token.") from error
