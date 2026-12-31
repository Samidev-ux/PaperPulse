from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class PaperStats:
    """The numbers a paper is ranked by."""

    paper_id: int
    published_at: datetime
    citations: int = 0
    stars_total: int = 0
    ratings: int = 0
    likes: int = 0
    dislikes: int = 0
