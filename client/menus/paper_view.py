"""One paper: its details and what a user can do with it."""

from client import console
from client.api_client import ApiClient
from client.formatting import STATUS_CHOICES, ask_status, show_detail
from client.menus.base import Menu, MenuOption, MenuResult, stay
from server.domain.enums import ReactionKind


class PaperView:
    def __init__(self, api: ApiClient, paper_id: int) -> None:
        self._api = api
        self._paper_id = paper_id

    def run(self) -> None:
        self._show()
        Menu(
            f"Paper {self._paper_id}",
            [
                MenuOption("Show details", stay(self._show)),
                MenuOption("Like", stay(lambda: self._react(ReactionKind.LIKE))),
                MenuOption("Dislike", stay(lambda: self._react(ReactionKind.DISLIKE))),
                MenuOption("Remove like or dislike", stay(self._remove_reaction)),
                MenuOption("Rate", stay(self._rate)),
                MenuOption("Remove rating", stay(self._remove_rating)),
                MenuOption("Save to reading list", stay(self._save)),
                MenuOption("Change reading status", stay(self._change_status)),
                MenuOption("Remove from reading list", stay(self._unsave)),
                MenuOption("Back", lambda: MenuResult.CLOSE),
            ],
        ).run()

    def _show(self) -> None:
        show_detail(self._api.get_paper(self._paper_id))

    def _react(self, kind: ReactionKind) -> None:
        console.show_message(self._api.react(self._paper_id, kind)["message"])

    def _rate(self) -> None:
        stars = console.ask_int("Stars (1-5)")
        if stars is None:
            return
        review = console.ask("Short review (optional)")
        console.show_message(self._api.rate(self._paper_id, stars, review)["message"])

    def _save(self) -> None:
        console.show_message(self._api.save_paper(self._paper_id)["message"])

    def _change_status(self) -> None:
        status = ask_status(f"New status, 1-{len(STATUS_CHOICES)}")
        if status is not None:
            console.show_message(self._api.change_status(self._paper_id, status)["message"])

    def _remove_reaction(self) -> None:
        console.show_message(self._api.remove_reaction(self._paper_id)["message"])

    def _remove_rating(self) -> None:
        console.show_message(self._api.remove_rating(self._paper_id)["message"])

    def _unsave(self) -> None:
        console.show_message(self._api.remove_from_reading_list(self._paper_id)["message"])
