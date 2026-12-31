"""Turns an arXiv Atom feed into FetchedPaper objects."""

import logging
import re
from datetime import datetime
from xml.etree import ElementTree

from server.core.clock import as_utc
from server.sources.base import FetchedPaper
from server.sources.errors import SourceParseError

logger = logging.getLogger(__name__)

_NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
_ABSTRACT_PATH_MARKER = "/abs/"
_VERSION_SUFFIX = re.compile(r"v\d+$")
_WHITESPACE = re.compile(r"\s+")


def parse_feed(feed_xml: str) -> list[FetchedPaper]:
    """Parse a feed. A broken feed raises; a single broken entry is logged and skipped."""
    try:
        root = ElementTree.fromstring(feed_xml)
    except ElementTree.ParseError as error:
        raise SourceParseError(f"arXiv returned invalid XML: {error}") from error

    papers: list[FetchedPaper] = []
    for entry in root.findall("atom:entry", _NAMESPACES):
        try:
            papers.append(_parse_entry(entry))
        except (ValueError, AttributeError) as error:
            logger.warning("Skipping an arXiv entry that could not be read: %s", error)
    return papers


def _parse_entry(entry: ElementTree.Element) -> FetchedPaper:
    abstract_url = _required_text(entry, "atom:id")
    return FetchedPaper(
        external_id=_external_id(abstract_url),
        title=_clean(_required_text(entry, "atom:title")),
        abstract=_clean(_required_text(entry, "atom:summary")),
        published_at=as_utc(datetime.fromisoformat(_required_text(entry, "atom:published"))),
        url=abstract_url,
        authors=[
            _clean(name.text)
            for name in entry.findall("atom:author/atom:name", _NAMESPACES)
            if name.text
        ],
        category_codes=_category_codes(entry),
    )


def _required_text(entry: ElementTree.Element, path: str) -> str:
    element = entry.find(path, _NAMESPACES)
    if element is None or not element.text or not element.text.strip():
        raise ValueError(f"missing <{path}>")
    return element.text.strip()


def _external_id(abstract_url: str) -> str:
    """http://arxiv.org/abs/2612.01234v2 -> 2612.01234 (the version is dropped)."""
    if _ABSTRACT_PATH_MARKER not in abstract_url:
        raise ValueError(f"unexpected arXiv id format: {abstract_url}")
    identifier = abstract_url.split(_ABSTRACT_PATH_MARKER, maxsplit=1)[1]
    return _VERSION_SUFFIX.sub("", identifier)


def _category_codes(entry: ElementTree.Element) -> list[str]:
    """Primary category first, then the cross-listed ones, without duplicates."""
    codes: list[str] = []
    primary = entry.find("arxiv:primary_category", _NAMESPACES)
    if primary is not None and primary.get("term"):
        codes.append(str(primary.get("term")))
    for category in entry.findall("atom:category", _NAMESPACES):
        term = category.get("term")
        if term and term not in codes:
            codes.append(term)
    return codes


def _clean(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()
