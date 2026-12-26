"""User menu."""

from client import console
from client.api_client import ApiClient
from client.menus.base import Menu, MenuOption, MenuResult, stay
from client.menus.notification_menu import NotificationMenu
from client.menus.paper_menu import PaperMenu


class UserMenu:
    def __init__(self, api: ApiClient, username: str) -> None:
        self._api = api
        self._username = username

    def run(self) -> None:
        papers = PaperMenu(self._api)
        alerts = NotificationMenu(self._api)
        Menu(
            "Please choose an option.",
            [
                MenuOption("Today's papers", stay(papers.today)),
                MenuOption("Papers by date range", stay(papers.by_date_range)),
                MenuOption("Papers by category", stay(papers.by_category)),
                MenuOption("Search papers", stay(papers.search)),
                MenuOption("My reading list", stay(papers.reading_list)),
                MenuOption("View categories", stay(self._show_categories)),
                MenuOption("Notifications", stay(alerts.show)),
                MenuOption("Alert settings", stay(alerts.settings)),
                MenuOption("Logout", lambda: MenuResult.CLOSE),
            ],
            username=self._username,
        ).run()

    def _show_categories(self) -> None:
        for category in self._api.list_categories():
            console.show_message(f"- {category['name']}")
