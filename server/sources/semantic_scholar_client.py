"""Semantic Scholar as a CitationLookup, using its batch endpoint."""

from server.sources.base import CitationLookup
from server.sources.errors import SourceParseError
from server.sources.http_client import HttpClient

_API_KEY_HEADER = "x-api-key"
_CITATION_FIELD = "citationCount"
MAX_BATCH_SIZE = 500


class SemanticScholarClient(CitationLookup):
    def __init__(self, http: HttpClient, base_url: str, api_key: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._headers = {_API_KEY_HEADER: api_key} if api_key else {}

    def citation_counts(self, external_ids: list[str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for start in range(0, len(external_ids), MAX_BATCH_SIZE):
            counts.update(self._batch(external_ids[start : start + MAX_BATCH_SIZE]))
        return counts

    def _batch(self, external_ids: list[str]) -> dict[str, int]:
        response = self._http.post(
            f"{self._base_url}/paper/batch",
            json={"ids": [f"ARXIV:{external_id}" for external_id in external_ids]},
            params={"fields": _CITATION_FIELD},
            headers=self._headers,
        )
        try:
            entries = response.json()
        except ValueError as error:
            raise SourceParseError("Semantic Scholar returned invalid JSON.") from error
        if not isinstance(entries, list) or len(entries) != len(external_ids):
            raise SourceParseError("Semantic Scholar returned an unexpected batch reply.")
        # Entries are in the order asked for; an unknown paper is null.
        return {
            external_id: entry[_CITATION_FIELD]
            for external_id, entry in zip(external_ids, entries, strict=True)
            if isinstance(entry, dict) and isinstance(entry.get(_CITATION_FIELD), int)
        }
