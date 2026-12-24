"""User menu. Browsing, search, reading list and notifications are added in later phases."""

from client import console
from client.api_client import ApiClient
from client.menus.base import Menu, MenuOption, MenuResult, stay


class UserMenu:
    def __init__(self, api: ApiClient, username: str) -> None:
        self._api = api
        self._username = username

    def run(self) -> None:
        Menu(
            "Please choose an option.",
            [
                MenuOption("View categories", stay(self._show_categories)),
                MenuOption("Logout", lambda: MenuResult.CLOSE),
            ],
            username=self._username,
        ).run()

    def _show_categories(self) -> None:
        for category in self._api.list_categories():
            console.show_message(f"- {category['name']}")
