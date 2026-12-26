"""Paper lists: browsing, search and the reading list."""

from collections.abc import Callable
from datetime import UTC, date, datetime

from client import console
from client.api_client import ApiClient, ApiError, JsonObject
from client.formatting import ask_status, paper_line
from client.menus.paper_view import PaperView
from server.domain.enums import PaperSort

SORT_LABELS = {
    PaperSort.RELEVANT: "Most relevant",
    PaperSort.TOP_RATED: "Top rated",
    PaperSort.MOST_CITED: "Most cited",
    PaperSort.NEWEST: "Newest",
}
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
        filters = self._ask_search_filters()
        if filters is not None:
            self._browse({"q": keyword, **filters})

    def reading_list(self) -> None:
        console.show_message("Filter by status (Enter a number, or 0 for all):")
        status = ask_status("Choose")
        filters: JsonObject = {"status": status} if status else {}

        def line(item: JsonObject) -> str:
            return f"{item['paperId']}. [{item['status']}] {item['title']}"

        self._page_through(lambda page: self._api.list_reading_list(page, filters), line)

    def _ask_search_filters(self) -> JsonObject | None:
        """The optional date and category filters. None if an answer was invalid."""
        filters: JsonObject = {}
        if console.confirm("Filter by date?"):
            dates = _ask_date_range()
            if dates is None:
                return None
            filters.update(dates)
        if console.confirm("Filter by category?"):
            category_id = self._ask_category()
            if category_id is None:
                return None
            filters["categoryId"] = category_id
        return filters

    def _browse(self, filters: JsonObject) -> None:
        sort = _ask_sort()
        self._page_through(
            lambda page: self._api.search_papers(page, {**filters, "sort": sort}), paper_line
        )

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
        try:
            PaperView(self._api, paper_id).run()
        except ApiError as error:  # an unknown ID: report it and stay on the list
            console.show_error(str(error))

    def _ask_category(self) -> int | None:
        for category in self._api.list_categories():
            console.show_message(f"{category['categoryId']}. {category['name']}")
        return console.ask_int("Category ID")


def _ask_sort() -> PaperSort:
    """Enter, or anything not listed, keeps the first order."""
    orders = list(SORT_LABELS)
    for number, order in enumerate(orders, start=1):
        console.show_message(f"{number}. {SORT_LABELS[order]}")
    choice = console.ask(f"Sort by (Enter for {SORT_LABELS[orders[0]]})")
    if choice.isdigit() and 1 <= int(choice) <= len(orders):
        return orders[int(choice) - 1]
    return orders[0]


def _ask_date_range() -> JsonObject | None:
    try:
        start = date.fromisoformat(console.ask("From (YYYY-MM-DD)"))
        end = date.fromisoformat(console.ask("To (YYYY-MM-DD)"))
    except ValueError:
        console.show_error("Please enter dates as YYYY-MM-DD.")
        return None
    return {"from": start.isoformat(), "to": end.isoformat()}
