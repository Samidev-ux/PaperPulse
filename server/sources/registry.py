"""Builds source clients from the Source rows an Admin manages."""

from collections.abc import Callable

import httpx

from server.core.encryption import SecretCipher
from server.models import Source
from server.sources.arxiv_source import ArxivSource
from server.sources.base import CitationLookup, PaperSource
from server.sources.errors import SourceError
from server.sources.http_client import HttpClient, RetryPolicy
from server.sources.semantic_scholar_client import SemanticScholarClient

ARXIV_SOURCE_NAME = "arXiv"
SEMANTIC_SCHOLAR_SOURCE_NAME = "Semantic Scholar"

PaperSourceFactory = Callable[[Source], PaperSource]


class UnknownSourceError(SourceError):
    """A Source row has a name no client is registered for."""


class SourceRegistry:
    """Maps a source name to its client. Each client gets its own rate limit."""

    def __init__(
        self,
        raw_client: httpx.Client,
        cipher: SecretCipher,
        paper_policy: RetryPolicy,
        citation_policy: RetryPolicy,
    ) -> None:
        self._raw_client = raw_client
        self._cipher = cipher
        self._paper_policy = paper_policy
        self._citation_policy = citation_policy

    def paper_source(self, source: Source) -> PaperSource:
        if source.name == ARXIV_SOURCE_NAME:
            return ArxivSource(HttpClient(self._raw_client, self._paper_policy), source.base_url)
        raise UnknownSourceError(f"No paper client for source '{source.name}'.")

    def citation_lookup(self, source: Source) -> CitationLookup:
        if source.name == SEMANTIC_SCHOLAR_SOURCE_NAME:
            http = HttpClient(self._raw_client, self._citation_policy)
            api_key = self._cipher.decrypt(source.api_key)
            return SemanticScholarClient(http, source.base_url, api_key)
        raise UnknownSourceError(f"No citation client for source '{source.name}'.")
