"""A numbered console menu that loops until an option asks it to close."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto

from client import console
from client.api_client import ApiError


class MenuResult(Enum):
    STAY = auto()
    CLOSE = auto()


MenuAction = Callable[[], MenuResult]


@dataclass(frozen=True)
class MenuOption:
    label: str
    action: MenuAction


class Menu:
    def __init__(self, title: str, options: list[MenuOption], username: str | None = None) -> None:
        self._title = title
        self._options = options
        self._username = username

    def run(self) -> None:
        while True:
            console.show_header(self._title, self._username)
            for number, listed in enumerate(self._options, start=1):
                console.show_message(f"{number}. {listed.label}")

            chosen = self._read_choice()
            if chosen is not None and self._perform(chosen) is MenuResult.CLOSE:
                return

    def _read_choice(self) -> MenuOption | None:
        choice = console.ask_int("Enter your option")
        if choice is None:
            return None
        if not 1 <= choice <= len(self._options):
            console.show_error(f"Choose a number from 1 to {len(self._options)}.")
            return None
        return self._options[choice - 1]

    @staticmethod
    def _perform(option: MenuOption) -> MenuResult:
        """Run an option; a server error is shown and the menu stays open."""
        try:
            return option.action()
        except ApiError as error:
            console.show_error(str(error))
            return MenuResult.STAY


def stay(action: Callable[[], None]) -> MenuAction:
    """Wrap an action that keeps the menu open afterwards."""

    def wrapped() -> MenuResult:
        action()
        return MenuResult.STAY

    return wrapped
