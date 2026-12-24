"""Decides a paper's category: source code first, then keyword rules."""

import re
from dataclasses import dataclass

from server.domain.enums import CategoryMethod
from server.models import Category


@dataclass(frozen=True)
class CategoryDecision:
    category_id: int | None
    method: CategoryMethod


UNDECIDED = CategoryDecision(category_id=None, method=CategoryMethod.NONE)


class CategoryEngine:
    """Rule-based categorisation. AI is a later, optional step for undecided papers."""

    def __init__(self, categories: list[Category]) -> None:
        self._categories = sorted(categories, key=lambda category: category.name.lower())

    def decide(self, category_codes: list[str], title: str, abstract: str) -> CategoryDecision:
        by_code = self._match_by_code(category_codes)
        if by_code is not None:
            return CategoryDecision(by_code.id, CategoryMethod.SOURCE)

        by_keyword = self._match_by_keywords(f"{title} {abstract}")
        if by_keyword is not None:
            return CategoryDecision(by_keyword.id, CategoryMethod.RULE)

        return UNDECIDED

    def _match_by_code(self, category_codes: list[str]) -> Category | None:
        """The paper's codes are tried in order, so its primary code wins."""
        for code in category_codes:
            for category in self._categories:
                if code in category.source_codes:
                    return category
        return None

    def _match_by_keywords(self, text: str) -> Category | None:
        """The category with the most distinct keyword hits wins; ties go alphabetically."""
        best_category: Category | None = None
        best_hits = 0
        for category in self._categories:
            hits = sum(1 for keyword in category.keywords if contains_whole_word(text, keyword))
            if hits > best_hits:
                best_category, best_hits = category, hits
        return best_category


def contains_whole_word(text: str, phrase: str) -> bool:
    """Case-insensitive whole-word match, so 'RAG' does not match 'storage'."""
    pattern = rf"(?<!\w){re.escape(phrase.strip())}(?!\w)"
    return bool(phrase.strip()) and re.search(pattern, text, flags=re.IGNORECASE) is not None
