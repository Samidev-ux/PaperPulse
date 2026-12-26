"""Fixed value sets used across the domain."""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "ADMIN"
    USER = "USER"


class SourceKind(StrEnum):
    """What a source supplies: the papers themselves, or extra data about them."""

    PAPERS = "PAPERS"
    CITATIONS = "CITATIONS"


class SourceStatus(StrEnum):
    NEVER_RUN = "NEVER_RUN"
    OK = "OK"
    FAILED = "FAILED"
    AUTH_FAILED = "AUTH_FAILED"


class FetchStatus(StrEnum):
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    INTERRUPTED = "INTERRUPTED"


class CheckpointStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    INCOMPLETE = "INCOMPLETE"  # something was skipped, so the window must not move
    COMPLETE = "COMPLETE"


class FetchTrigger(StrEnum):
    ADMIN = "ADMIN"
    SCHEDULER = "SCHEDULER"
    STARTUP = "STARTUP"


class CategoryMethod(StrEnum):
    """How a paper's category was decided."""

    SOURCE = "SOURCE"
    RULE = "RULE"
    AI = "AI"
    NONE = "NONE"


class ReactionKind(StrEnum):
    LIKE = "LIKE"
    DISLIKE = "DISLIKE"


class ReadingStatus(StrEnum):
    UNREAD = "UNREAD"
    READING = "READING"
    DONE = "DONE"


class PaperSort(StrEnum):
    RELEVANT = "relevant"
    TOP_RATED = "top_rated"
    MOST_CITED = "most_cited"
    NEWEST = "newest"
