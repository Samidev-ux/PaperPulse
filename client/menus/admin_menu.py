"""Admin menu: sources, categories and fetches."""

from typing import Any

from client import console
from client.api_client import ApiClient, JsonObject
from client.menus.base import Menu, MenuOption, MenuResult, stay
from client.menus.notification_menu import NotificationMenu

_NEVER = "never"


class AdminMenu:
    def __init__(self, api: ApiClient, username: str) -> None:
        self._api = api
        self._username = username

    def run(self) -> None:
        Menu(
            "A D M I N",
            [
                MenuOption("View external sources and status", stay(self._list_sources)),
                MenuOption("View source details", stay(self._show_source)),
                MenuOption("Update source details / API key", stay(self._update_source)),
                MenuOption("Add new category", stay(self._add_category)),
                MenuOption("Fetch now", stay(self._fetch_now)),
                MenuOption("View fetch logs", stay(self._show_fetch_logs)),
                MenuOption("Notifications", stay(NotificationMenu(self._api).show)),
                MenuOption("Logout", lambda: MenuResult.CLOSE),
            ],
            username=self._username,
        ).run()

    def _list_sources(self) -> None:
        for source in self._api.list_sources():
            state = "Active" if source["isActive"] else "Not active"
            if source["pausedUntil"]:
                state += f" (paused until {_short_time(source['pausedUntil'])} UTC)"
            last_accessed = _short_time(source["lastAccessedAt"])
            console.show_message(
                f"{source['sourceId']}. {source['name']} - {state} - {source['lastStatus']}"
                f" - last accessed: {last_accessed}"
            )

    def _show_source(self) -> None:
        source_id = console.ask_int("Enter the source ID")
        if source_id is None:
            return
        source = self._api.get_source(source_id)
        console.show_message(f"Name:     {source['name']}")
        console.show_message(f"Supplies: {source['kind']}")
        console.show_message(f"Base URL: {source['baseUrl']}")
        console.show_message(f"API key:  {source['apiKey'] or '(none)'}")

    def _update_source(self) -> None:
        source_id = console.ask_int("Enter the source ID")
        if source_id is None:
            return
        console.show_message("Press Enter to keep a value unchanged.")
        changes: JsonObject = {}
        api_key = console.ask_password("New API key")
        if api_key:
            changes["apiKey"] = api_key
        base_url = console.ask("New base URL")
        if base_url:
            changes["baseUrl"] = base_url
        active = console.ask("Active? (y/n)").lower()
        if active in {"y", "n"}:
            changes["isActive"] = active == "y"
        if not changes:
            console.show_message("Nothing to update.")
            return
        self._api.update_source(source_id, changes)
        console.show_message("Source updated.")

    def _add_category(self) -> None:
        name = console.ask("Category name")
        codes = console.ask_list("arXiv codes, comma-separated (for example cs.CL, cs.AI)")
        keywords = console.ask_list("Keywords, comma-separated")
        category = self._api.add_category(name, codes, keywords)
        console.show_message(f"Category '{category['name']}' added.")

    def _fetch_now(self) -> None:
        console.show_message(self._api.start_fetch()["message"])

    def _show_fetch_logs(self) -> None:
        logs = self._api.list_fetch_logs()
        if not logs:
            console.show_message("No fetches yet.")
            return
        for log in logs:
            console.show_message(_format_log(log))


def _format_log(log: JsonObject) -> str:
    line = (
        f"{_short_time(log['startedAt'])}  source {log['sourceId']}  {log['status']:<11}  "
        f"added {log['papersAdded']}, skipped {log['papersSkipped']}  ({log['trigger']})"
    )
    if log["errorMessage"]:
        line += f"\n    {log['errorMessage']}"
    return line


def _short_time(value: Any) -> str:
    """'2026-12-24T07:00:12.123+00:00' -> '2026-12-24 07:00'."""
    if not value:
        return _NEVER
    return str(value).replace("T", " ")[:16]
