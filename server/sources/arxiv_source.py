"""arXiv as a PaperSource."""

from server.sources.arxiv_parser import parse_feed
from server.sources.base import FetchedPaper, PaperSource
from server.sources.http_client import HttpClient

_SORT_BY = "submittedDate"
_SORT_ORDER = "descending"


class ArxivSource(PaperSource):
    def __init__(self, http: HttpClient, base_url: str) -> None:
        self._http = http
        self._base_url = base_url

    def fetch_page(
        self, category_codes: list[str], start: int, page_size: int
    ) -> list[FetchedPaper]:
        response = self._http.get(
            self._base_url,
            params={
                "search_query": " OR ".join(f"cat:{code}" for code in category_codes),
                "sortBy": _SORT_BY,
                "sortOrder": _SORT_ORDER,
                "start": start,
                "max_results": page_size,
            },
        )
        return parse_feed(response.text)
