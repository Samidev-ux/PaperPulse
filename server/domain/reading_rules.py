"""Which reading-status changes are allowed."""

from server.domain.enums import ReadingStatus

ALLOWED_CHANGES: dict[ReadingStatus, frozenset[ReadingStatus]] = {
    ReadingStatus.UNREAD: frozenset({ReadingStatus.READING}),
    ReadingStatus.READING: frozenset({ReadingStatus.DONE}),
    ReadingStatus.DONE: frozenset({ReadingStatus.READING}),  # reading it again
}


def can_change(current: ReadingStatus, new: ReadingStatus) -> bool:
    return new in ALLOWED_CHANGES[current]
