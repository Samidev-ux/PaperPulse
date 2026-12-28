"""The only place the client talks HTTP. Menus call these methods and never build URLs."""

from dataclasses import dataclass
from typing import Any

import requests

from client.config import REQUEST_TIMEOUT_SECONDS

JsonObject = dict[str, Any]
_ERROR_KEY = "error"
_FIRST_ERROR_STATUS = 400
_ALL_ON_ONE_PAGE = {"pageSize": 100}
_LIST_PAGE_SIZE = 10
_LOG_PAGE_SIZE = 20


class ApiError(Exception):
    """The server answered with an error, or could not be reached."""


@dataclass(frozen=True)
class UserSession:
    username: str
    role: str


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url
        self._http = requests.Session()
        self._token: str | None = None

    # Authentication

    def register(self, username: str, email: str, password: str) -> JsonObject:
        body = {"username": username, "email": email, "password": password}
        return self._request("POST", "/api/auth/register", json=body)

    def login(self, email: str, password: str) -> UserSession:
        body = self._request("POST", "/api/auth/login", json={"email": email, "password": password})
        self._token = body["token"]
        return UserSession(username=body["username"], role=body["role"])

    def logout(self) -> None:
        self._token = None

    # Categories

    def list_categories(self) -> list[JsonObject]:
        return self._items("/api/categories")

    # Papers and reading list

    def search_papers(self, page: int, filters: JsonObject) -> JsonObject:
        return self._request(
            "GET", "/api/papers", params={**filters, "page": page, "pageSize": _LIST_PAGE_SIZE}
        )

    def get_paper(self, paper_id: int) -> JsonObject:
        return self._request("GET", f"/api/papers/{paper_id}")

    def rate(self, paper_id: int, stars: int, review: str) -> JsonObject:
        body = {"stars": stars, "review": review}
        return self._request("PUT", f"/api/papers/{paper_id}/rating", json=body)

    def react(self, paper_id: int, kind: str) -> JsonObject:
        return self._request("PUT", f"/api/papers/{paper_id}/reaction", json={"kind": kind})

    def remove_rating(self, paper_id: int) -> JsonObject:
        return self._request("DELETE", f"/api/papers/{paper_id}/rating")

    def remove_reaction(self, paper_id: int) -> JsonObject:
        return self._request("DELETE", f"/api/papers/{paper_id}/reaction")

    def remove_from_reading_list(self, paper_id: int) -> JsonObject:
        return self._request("DELETE", f"/api/reading-list/{paper_id}")

    def save_paper(self, paper_id: int) -> JsonObject:
        return self._request("POST", "/api/reading-list", json={"paperId": paper_id})

    def change_status(self, paper_id: int, status: str) -> JsonObject:
        return self._request("PATCH", f"/api/reading-list/{paper_id}", json={"status": status})

    def list_reading_list(self, page: int, filters: JsonObject) -> JsonObject:
        params = {**filters, "page": page, "pageSize": _LIST_PAGE_SIZE}
        return self._request("GET", "/api/reading-list", params=params)

    # Notifications

    def list_notifications(self, page: int) -> JsonObject:
        return self._request(
            "GET", "/api/notifications", params={"page": page, "pageSize": _LOG_PAGE_SIZE}
        )

    def get_preferences(self) -> JsonObject:
        return self._request("GET", "/api/notifications/preferences")

    def update_preferences(self, preferences: JsonObject) -> JsonObject:
        return self._request("PUT", "/api/notifications/preferences", json=preferences)

    def mark_notifications_read(self, notification_ids: list[int]) -> JsonObject:
        body = {"notificationIds": notification_ids}
        return self._request("POST", "/api/notifications/read", json=body)

    def send_email_code(self) -> JsonObject:
        return self._request("POST", "/api/auth/email/code")

    def verify_email(self, code: str) -> JsonObject:
        return self._request("POST", "/api/auth/email/verify", json={"code": code})

    # Admin

    def list_sources(self) -> list[JsonObject]:
        return self._items("/api/admin/sources")

    def get_source(self, source_id: int) -> JsonObject:
        return self._request("GET", f"/api/admin/sources/{source_id}")

    def update_source(self, source_id: int, changes: JsonObject) -> JsonObject:
        return self._request("PUT", f"/api/admin/sources/{source_id}", json=changes)

    def add_category(self, name: str, source_codes: list[str], keywords: list[str]) -> JsonObject:
        body = {"name": name, "sourceCodes": source_codes, "keywords": keywords}
        return self._request("POST", "/api/admin/categories", json=body)

    def start_fetch(self) -> JsonObject:
        return self._request("POST", "/api/admin/fetch")

    def list_fetch_logs(self) -> list[JsonObject]:
        return self._items("/api/admin/fetch-logs", {"pageSize": _LOG_PAGE_SIZE})

    # Plumbing

    def _items(self, path: str, params: JsonObject = _ALL_ON_ONE_PAGE) -> list[JsonObject]:
        items: list[JsonObject] = self._request("GET", path, params=params)["items"]
        return items

    def _request(
        self,
        method: str,
        path: str,
        json: JsonObject | None = None,
        params: JsonObject | None = None,
    ) -> JsonObject:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            response = self._http.request(
                method,
                self._base_url + path,
                json=json,
                params=params,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as error:
            raise ApiError(f"Cannot reach the server at {self._base_url}.") from error

        if response.status_code >= _FIRST_ERROR_STATUS:
            raise ApiError(_error_message(response))
        result: JsonObject = response.json()
        return result


def _error_message(response: requests.Response) -> str:
    try:
        return str(response.json().get(_ERROR_KEY, response.reason))
    except ValueError:
        return f"Server error (HTTP {response.status_code})."
