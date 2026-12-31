"""Registration rules for usernames and passwords, shared by server and client."""

import re

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PASSWORD_MIN_LENGTH = 8
_HAS_LETTER = re.compile(r"[A-Za-z]")
_HAS_DIGIT = re.compile(r"\d")
_HAS_SYMBOL = re.compile(r"[^A-Za-z0-9]")

USERNAME_RULE = "Username must be 3-20 characters: letters, digits or underscores."
PASSWORD_RULE = (
    f"Password must be at least {PASSWORD_MIN_LENGTH} characters "
    "and include a letter, a digit and a symbol."
)


def is_valid_username(username: str) -> bool:
    return bool(USERNAME_PATTERN.fullmatch(username))


def is_strong_password(password: str) -> bool:
    return (
        len(password) >= PASSWORD_MIN_LENGTH
        and bool(_HAS_LETTER.search(password))
        and bool(_HAS_DIGIT.search(password))
        and bool(_HAS_SYMBOL.search(password))
    )
