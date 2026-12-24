"""Semantic Scholar as a CitationLookup."""

from http import HTTPStatus

from server.sources.base import CitationLookup
from server.sources.errors import SourceParseError, SourceRequestError
from server.sources.http_client import HttpClient

_API_KEY_HEADER = "x-api-key"
_CITATION_FIELD = "citationCount"


class SemanticScholarClient(CitationLookup):
    def __init__(self, http: HttpClient, base_url: str, api_key: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._headers = {_API_KEY_HEADER: api_key} if api_key else {}

    def citation_count(self, external_id: str) -> int | None:
        url = f"{self._base_url}/paper/arXiv:{external_id}"
        try:
            response = self._http.get(
                url, params={"fields": _CITATION_FIELD}, headers=self._headers
            )
        except SourceRequestError as error:
            if error.status_code == HTTPStatus.NOT_FOUND:
                return None  # a brand-new paper is often not indexed yet
            raise

        try:
            body = response.json()
        except ValueError as error:
            raise SourceParseError("Semantic Scholar returned invalid JSON.") from error
        value = body.get(_CITATION_FIELD) if isinstance(body, dict) else None
        return value if isinstance(value, int) else None
