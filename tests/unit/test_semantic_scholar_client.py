import json

import httpx
import pytest

from server.sources.errors import SourceParseError
from server.sources.http_client import HttpClient, RetryPolicy
from server.sources.semantic_scholar_client import MAX_BATCH_SIZE, SemanticScholarClient


def client(handler: httpx.MockTransport) -> SemanticScholarClient:
    policy = RetryPolicy(max_retries=0, backoff_base_seconds=0, min_interval_seconds=0)
    return SemanticScholarClient(
        HttpClient(httpx.Client(transport=handler), policy), "https://s2.test", "key"
    )


def test_counts_are_matched_to_the_ids_and_unknown_papers_left_out() -> None:
    def reply(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-api-key"] == "key"
        assert json.loads(request.content) == {"ids": ["ARXIV:1", "ARXIV:2"]}
        return httpx.Response(200, json=[{"citationCount": 7}, None])

    assert client(httpx.MockTransport(reply)).citation_counts(["1", "2"]) == {"1": 7}


def test_large_requests_are_split() -> None:
    sizes: list[int] = []

    def reply(request: httpx.Request) -> httpx.Response:
        sizes.append(len(json.loads(request.content)["ids"]))
        return httpx.Response(200, json=[None] * sizes[-1])

    ids = [str(number) for number in range(MAX_BATCH_SIZE + 1)]
    client(httpx.MockTransport(reply)).citation_counts(ids)

    assert sizes == [MAX_BATCH_SIZE, 1]


def test_an_unexpected_reply_is_a_parse_error() -> None:
    reply = httpx.MockTransport(lambda _request: httpx.Response(200, json={"error": "x"}))
    with pytest.raises(SourceParseError):
        client(reply).citation_counts(["1"])
