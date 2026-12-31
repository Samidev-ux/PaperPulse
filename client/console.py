"""Console input and output helpers. Menus use these instead of print() and input()."""

import getpass
from datetime import datetime

SEPARATOR_WIDTH = 60
_DATE_FORMAT = "%d-%b-%Y"
_TIME_FORMAT = "%I:%M %p"


def show_header(title: str, username: str | None = None) -> None:
    print("\n" + "=" * SEPARATOR_WIDTH)
    if username:
        now = datetime.now()
        print(
            f"Welcome, {username}!  Date: {now.strftime(_DATE_FORMAT)}  "
            f"Time: {now.strftime(_TIME_FORMAT).lstrip('0')}"
        )
    print(title)
    print("=" * SEPARATOR_WIDTH)


def show_message(message: str) -> None:
    print(message)


def show_error(message: str) -> None:
    print(f"Error: {message}")


def ask(label: str) -> str:
    return input(f"{label}: ").strip()


def ask_password(label: str = "Password") -> str:
    return getpass.getpass(f"{label}: ")


def ask_int(label: str) -> int | None:
    """Return the number typed, or None (with a message) if it is not a whole number."""
    raw_value = ask(label)
    if not raw_value.isdigit():
        show_error("Please enter a number.")
        return None
    return int(raw_value)


def ask_list(label: str) -> list[str]:
    """Read a comma-separated list, for example 'cs.CL, cs.AI'."""
    return [item.strip() for item in ask(label).split(",") if item.strip()]


def confirm(label: str) -> bool:
    return ask(f"{label} (y/n)").lower() == "y"
