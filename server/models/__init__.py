"""ORM models. Importing this package registers every table on Base.metadata."""

from server.models.category import Category
from server.models.fetch_log import FetchLog
from server.models.paper import Paper
from server.models.source import Source
from server.models.user import User

__all__ = ["Category", "FetchLog", "Paper", "Source", "User"]
