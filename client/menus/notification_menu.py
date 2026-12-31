"""Alerts and alert settings."""

from client import console
from client.api_client import ApiClient, JsonObject


class NotificationMenu:
    def __init__(self, api: ApiClient) -> None:
        self._api = api

    def show(self) -> None:
        page = 1
        while True:
            result = self._api.list_notifications(page)
            if not result["items"]:
                console.show_message("No notifications.")
                return
            for item in result["items"]:
                console.show_message(_line(item))
            self._mark_read(result["items"])
            if page * result["pageSize"] >= result["total"]:
                return
            if console.ask("n = older, Enter = back").lower() != "n":
                return
            page += 1

    def settings(self) -> None:
        current = self._api.get_preferences()
        for category in self._api.list_categories():
            followed = "*" if category["categoryId"] in current["categoryIds"] else " "
            console.show_message(f"{followed} {category['categoryId']}. {category['name']}")
        console.show_message(f"Keywords: {', '.join(current['keywords']) or '(none)'}")
        console.show_message(f"Email alerts: {'on' if current['emailEnabled'] else 'off'}")
        console.show_message("Press Enter to keep a value. Type - to clear a list.")

        ids = console.ask_list("Category IDs to follow, comma-separated")
        if ids and ids != ["-"] and not all(value.isdigit() for value in ids):
            console.show_error("Category IDs must be numbers.")
            return
        keywords = console.ask_list("Keywords, comma-separated")
        email = console.ask("Email alerts? (y/n)").lower()

        if ids:
            current["categoryIds"] = [] if ids == ["-"] else [int(value) for value in ids]
        if keywords:
            current["keywords"] = [] if keywords == ["-"] else keywords
        if email in {"y", "n"}:
            current["emailEnabled"] = email == "y"
        self._api.update_preferences(current)
        console.show_message("Alert settings saved.")
        if current["emailEnabled"] and not current["emailVerified"]:
            self._verify_email()

    def _mark_read(self, items: list[JsonObject]) -> None:
        unread = [item["notificationId"] for item in items if not item["isRead"]]
        if unread:
            self._api.mark_notifications_read(unread)

    def _verify_email(self) -> None:
        console.show_message("Email alerts are only sent to a verified address.")
        if not console.confirm("Verify your email now?"):
            return
        console.show_message(self._api.send_email_code()["message"])
        console.show_message(self._api.verify_email(console.ask("Code"))["message"])


def _line(item: JsonObject) -> str:
    paper = f" (paper {item['paperId']})" if item["paperId"] else ""
    marker = " " if item["isRead"] else "*"
    return f"{marker} {item['createdAt'][:10]}  {item['message']}{paper}"
