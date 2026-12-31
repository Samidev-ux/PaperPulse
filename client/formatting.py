"""How papers look on the console, and the choices offered about them."""

from client import console
from client.api_client import JsonObject
from server.domain.enums import ReadingStatus

STATUS_CHOICES = list(ReadingStatus)


def ask_status(label: str) -> ReadingStatus | None:
    """Offer the reading statuses by number. None if the user picks none of them."""
    for number, status in enumerate(STATUS_CHOICES, start=1):
        console.show_message(f"{number}. {status.title()}")
    choice = console.ask_int(label)
    if choice is None or not 1 <= choice <= len(STATUS_CHOICES):
        return None
    return STATUS_CHOICES[choice - 1]


def paper_line(paper: JsonObject) -> str:
    stars = paper["averageStars"] or "-"
    return (
        f"{paper['paperId']}. {paper['title']}\n"
        f"    {paper['category']} | {paper['publishedAt'][:10]} | cited {paper['citationCount']}"
        f" | stars {stars} | likes {paper['likes']}"
    )


def show_detail(paper: JsonObject) -> None:
    console.show_message(f"\n{paper_line(paper)}")
    console.show_message(f"Authors: {', '.join(paper['authors'])}")
    console.show_message(f"Link:    {paper['paperUrl']}")
    console.show_message(f"\nSummary:\n{paper['summary']}")
    console.show_message(f"\nAbstract:\n{paper['abstract']}\n")
    console.show_message(
        f"Your rating: {paper['myStars'] or '-'}  Your reaction: {paper['myReaction'] or '-'}"
        f"  Reading status: {paper['readingStatus'] or 'not saved'}"
    )
    if paper["myReview"]:
        console.show_message(f"Your review: {paper['myReview']}")
