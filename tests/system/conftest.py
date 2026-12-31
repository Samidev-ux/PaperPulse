from collections.abc import Iterator

import pytest

from server.core.config import Settings
from tests.system.fakes import FakeApis, MailSink


@pytest.fixture
def apis() -> Iterator[FakeApis]:
    fake = FakeApis()
    yield fake
    fake.close()


@pytest.fixture
def mail() -> Iterator[MailSink]:
    sink = MailSink()
    yield sink
    sink.close()


@pytest.fixture
def settings(settings: Settings, apis: FakeApis, mail: MailSink) -> Settings:
    """The normal test settings, pointed at the local fakes."""
    return settings.model_copy(
        update={
            "arxiv_base_url": apis.url,
            "semantic_scholar_base_url": apis.url,
            "smtp_port": mail.port,
            "http_max_retries": 2,
            "http_backoff_base_seconds": 0,
            "http_citation_min_interval_seconds": 0,
            "fetch_page_size": 2,
        }
    )
