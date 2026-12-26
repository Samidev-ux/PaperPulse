"""Paper lists, the detail view and the reading list."""

from collections.abc import Callable
from datetime import UTC, date, datetime

from client import console
from client.api_client import ApiClient, ApiError, JsonObject
from client.menus.base import Menu, MenuOption, MenuResult, stay

SORT_CHOICES = ["relevant", "top_rated", "most_cited", "newest"]
STATUS_CHOICES = ["UNREAD", "READING", "DONE"]
_NEXT, _PREVIOUS = "n", "p"


class PaperMenu:
    def __init__(self, api: ApiClient) -> None:
        self._api = api

    def today(self) -> None:
        today = datetime.now(UTC).date().isoformat()
        self._browse({"from": today, "to": today})

    def by_date_range(self) -> None:
        dates = _ask_date_range()
        if dates is not None:
            self._browse(dates)

    def by_category(self) -> None:
        category_id = self._ask_category()
        if category_id is not None:
            self._browse({"categoryId": category_id})

    def search(self) -> None:
        keyword = console.ask("Keyword")
        if not keyword:
            console.show_error("Please enter a keyword.")
            return
        filters: JsonObject = {"q": keyword}
        if console.ask("Filter by date? (y/n)").lower() == "y":
            dates = _ask_date_range()
            if dates is None:
                return
            filters.update(dates)
        if console.ask("Filter by category? (y/n)").lower() == "y":
            category_id = self._ask_category()
            if category_id is None:
                return
            filters["categoryId"] = category_id
        self._browse(filters)

    def reading_list(self) -> None:
        console.show_message("Status filter: 0. All  1. Unread  2. Reading  3. Done")
        choice = console.ask_int("Choose")
        filters: JsonObject = {}
        if choice and 1 <= choice <= len(STATUS_CHOICES):
            filters["status"] = STATUS_CHOICES[choice - 1]

        def show(item: JsonObject) -> str:
            return f"{item['paperId']}. [{item['status']}] {item['title']}"

        self._page_through(lambda page: self._api.list_reading_list(page, filters), show)

    def _browse(self, filters: JsonObject) -> None:
        console.show_message("Sort: 1. Most relevant  2. Top rated  3. Most cited  4. Newest")
        choice = console.ask("Choose (Enter for Most relevant)")
        if choice in {"2", "3", "4"}:
            filters = {**filters, "sort": SORT_CHOICES[int(choice) - 1]}
        self._page_through(lambda page: self._api.search_papers(page, filters), _paper_line)

    def _page_through(
        self, load: Callable[[int], JsonObject], show: Callable[[JsonObject], str]
    ) -> None:
        page = 1
        while True:
            result = load(page)
            if not result["items"]:
                console.show_message("Nothing found.")
                return
            pages = -(-result["total"] // result["pageSize"])
            console.show_message(f"\nPage {page} of {pages} ({result['total']} results)")
            for item in result["items"]:
                console.show_message(show(item))
            choice = console.ask("Paper ID to open, n = next, p = previous, Enter = back").lower()
            if choice == _NEXT:
                page = min(page + 1, pages)
            elif choice == _PREVIOUS:
                page = max(page - 1, 1)
            elif choice.isdigit():
                self._open(int(choice))
            else:
                return

    def _open(self, paper_id: int) -> None:
        def view() -> None:
            _show_detail(self._api.get_paper(paper_id))

        def react(kind: str) -> None:
            console.show_message(self._api.react(paper_id, kind)["message"])

        def rate() -> None:
            stars = console.ask_int("Stars (1-5)")
            if stars is None:
                return
            review = console.ask("Short review (optional)")
            console.show_message(self._api.rate(paper_id, stars, review)["message"])

        def save() -> None:
            console.show_message(self._api.save_paper(paper_id)["message"])

        def change_status() -> None:
            console.show_message("New status: 1. Unread  2. Reading  3. Done")
            choice = console.ask_int("Choose")
            if choice is None or not 1 <= choice <= len(STATUS_CHOICES):
                return
            status = STATUS_CHOICES[choice - 1]
            console.show_message(self._api.change_status(paper_id, status)["message"])

        try:
            view()
        except ApiError as error:  # an unknown ID: report it and stay on the list
            console.show_error(str(error))
            return
        Menu(
            f"Paper {paper_id}",
            [
                MenuOption("Show details", stay(view)),
                MenuOption("Like", stay(lambda: react("LIKE"))),
                MenuOption("Dislike", stay(lambda: react("DISLIKE"))),
                MenuOption("Rate", stay(rate)),
                MenuOption("Save to reading list", stay(save)),
                MenuOption("Change reading status", stay(change_status)),
                MenuOption("Back", lambda: MenuResult.CLOSE),
            ],
        ).run()

    def _ask_category(self) -> int | None:
        for category in self._api.list_categories():
            console.show_message(f"{category['categoryId']}. {category['name']}")
        return console.ask_int("Category ID")


def _ask_date_range() -> JsonObject | None:
    try:
        start = date.fromisoformat(console.ask("From (YYYY-MM-DD)"))
        end = date.fromisoformat(console.ask("To (YYYY-MM-DD)"))
    except ValueError:
        console.show_error("Please enter dates as YYYY-MM-DD.")
        return None
    return {"from": start.isoformat(), "to": end.isoformat()}


def _paper_line(paper: JsonObject) -> str:
    stars = paper["averageStars"] or "-"
    return (
        f"{paper['paperId']}. {paper['title']}\n"
        f"    {paper['category']} | {paper['publishedAt'][:10]} | cited {paper['citationCount']}"
        f" | stars {stars} | likes {paper['likes']}"
    )


def _show_detail(paper: JsonObject) -> None:
    console.show_message(f"\n{_paper_line(paper)}")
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
