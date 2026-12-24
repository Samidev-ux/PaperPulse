import httpx
import pytest

from server.sources.errors import SourceParseError
from server.sources.http_client import HttpClient, RetryPolicy
from server.sources.semantic_scholar_client import SemanticScholarClient

POLICY = RetryPolicy(max_retries=0, backoff_base_seconds=0.0, min_interval_seconds=0.0)


def client_returning(response: httpx.Response) -> SemanticScholarClient:
    raw = httpx.Client(transport=httpx.MockTransport(lambda _request: response))
    return SemanticScholarClient(HttpClient(raw, POLICY), "https://s2.test/graph/v1", api_key="")


def test_reads_the_citation_count() -> None:
    lookup = client_returning(httpx.Response(200, json={"citationCount": 12}))
    assert lookup.citation_count("2612.01234") == 12


def test_unknown_paper_gives_none() -> None:
    assert client_returning(httpx.Response(404)).citation_count("2612.01234") is None


def test_invalid_json_is_a_parse_error() -> None:
    with pytest.raises(SourceParseError):
        client_returning(httpx.Response(200, text="not json")).citation_count("2612.01234")
