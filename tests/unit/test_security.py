import pytest

from server.core.security import TokenClaims, TokenService, hash_password, verify_password
from server.domain.enums import Role
from server.domain.exceptions import AuthenticationError

SECRET = "a-test-secret-that-is-long-enough-for-hs256"


def test_password_hash_verifies_only_the_right_password() -> None:
    password_hash = hash_password("StrongPass@123")
    assert verify_password("StrongPass@123", password_hash)
    assert not verify_password("WrongPass@123", password_hash)


def test_token_round_trip_keeps_user_and_role() -> None:
    tokens = TokenService(SECRET, "HS256", expiry_minutes=5)
    claims = tokens.verify(tokens.issue(TokenClaims(user_id=7, role=Role.ADMIN)))
    assert claims == TokenClaims(user_id=7, role=Role.ADMIN)


def test_expired_token_is_rejected() -> None:
    tokens = TokenService(SECRET, "HS256", expiry_minutes=-1)
    token = tokens.issue(TokenClaims(user_id=7, role=Role.USER))
    with pytest.raises(AuthenticationError, match="expired"):
        tokens.verify(token)


def test_token_signed_with_another_secret_is_rejected() -> None:
    other = TokenService(SECRET + "-other", "HS256", expiry_minutes=5)
    token = other.issue(TokenClaims(user_id=7, role=Role.USER))
    with pytest.raises(AuthenticationError):
        TokenService(SECRET, "HS256", expiry_minutes=5).verify(token)
