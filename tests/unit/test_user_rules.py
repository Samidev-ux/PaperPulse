import pytest

from server.domain.user_rules import is_strong_password, is_valid_username


@pytest.mark.parametrize("username", ["sami", "sami_01", "ABC", "a" * 20])
def test_valid_usernames(username: str) -> None:
    assert is_valid_username(username)


@pytest.mark.parametrize("username", ["ab", "a" * 21, "sami khan", "sami!", ""])
def test_invalid_usernames(username: str) -> None:
    assert not is_valid_username(username)


def test_strong_password_needs_letter_digit_and_symbol() -> None:
    assert is_strong_password("StrongPass@123")


@pytest.mark.parametrize("password", ["Short@1", "NoDigits@@", "NoSymbol123", "12345678@"])
def test_weak_passwords(password: str) -> None:
    assert not is_strong_password(password)
