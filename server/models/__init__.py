"""ORM models. Importing this package registers every table on Base.metadata."""

from server.models.category import Category
from server.models.feedback import Rating, Reaction, ReadingItem
from server.models.fetch_checkpoint import FetchCheckpoint
from server.models.fetch_lock import FetchLock
from server.models.fetch_log import FetchLog
from server.models.notification import Notification, NotificationPreference
from server.models.paper import Paper
from server.models.source import Source
from server.models.user import User

__all__ = [
    "Category",
    "FetchCheckpoint",
    "FetchLock",
    "FetchLog",
    "Notification",
    "NotificationPreference",
    "Paper",
    "Rating",
    "Reaction",
    "ReadingItem",
    "Source",
    "User",
]
