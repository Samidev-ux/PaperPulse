"""The only place the client talks HTTP. Menus call these methods and never build URLs."""

from dataclasses import dataclass
from typing import Any

import requests

from client.config import REQUEST_TIMEOUT_SECONDS

JsonObject = dict[str, Any]
_ERROR_KEY = "error"
_FIRST_ERROR_STATUS = 400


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
        return self._request_list("GET", "/api/categories")

    # Admin

    def list_sources(self) -> list[JsonObject]:
        return self._request_list("GET", "/api/admin/sources")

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
        return self._request_list("GET", "/api/admin/fetch-logs")

    # Plumbing

    def _request_list(self, method: str, path: str) -> list[JsonObject]:
        result: list[JsonObject] = self._send(method, path)
        return result

    def _request(self, method: str, path: str, json: JsonObject | None = None) -> JsonObject:
        result: JsonObject = self._send(method, path, json)
        return result

    def _send(self, method: str, path: str, json: JsonObject | None = None) -> Any:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            response = self._http.request(
                method,
                self._base_url + path,
                json=json,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as error:
            raise ApiError(f"Cannot reach the server at {self._base_url}.") from error

        if response.status_code >= _FIRST_ERROR_STATUS:
            raise ApiError(_error_message(response))
        return response.json()


def _error_message(response: requests.Response) -> str:
    try:
        return str(response.json().get(_ERROR_KEY, response.reason))
    except ValueError:
        return f"Server error (HTTP {response.status_code})."
