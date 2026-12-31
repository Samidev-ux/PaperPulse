from datetime import UTC, datetime

import pytest

from server.sources.arxiv_parser import parse_feed
from server.sources.errors import SourceParseError

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2612.01234v2</id>
    <published>2026-12-08T17:59:01Z</published>
    <title>Efficient Retrieval-Augmented
      Generation for Long Documents</title>
    <summary>  We study long documents.  </summary>
    <author><name>A. Rao</name></author>
    <author><name>M. Chen</name></author>
    <arxiv:primary_category term="cs.CL" scheme="http://arxiv.org/schemas/atom"/>
    <category term="cs.CL" scheme="http://arxiv.org/schemas/atom"/>
    <category term="cs.AI" scheme="http://arxiv.org/schemas/atom"/>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2612.09999v1</id>
    <published>2026-12-08T10:00:00Z</published>
    <summary>An entry with no title is skipped.</summary>
  </entry>
</feed>"""


def test_parses_a_complete_entry() -> None:
    [paper] = parse_feed(FEED)
    assert paper.external_id == "2612.01234"
    assert paper.title == "Efficient Retrieval-Augmented Generation for Long Documents"
    assert paper.abstract == "We study long documents."
    assert paper.authors == ["A. Rao", "M. Chen"]
    assert paper.category_codes == ["cs.CL", "cs.AI"]
    assert paper.published_at == datetime(2026, 12, 8, 17, 59, 1, tzinfo=UTC)


def test_invalid_xml_raises_a_parse_error() -> None:
    with pytest.raises(SourceParseError):
        parse_feed("<feed><entry>")


def test_empty_feed_gives_no_papers() -> None:
    assert parse_feed('<feed xmlns="http://www.w3.org/2005/Atom"></feed>') == []
