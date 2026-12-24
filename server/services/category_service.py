"""Paper categories: listing and Admin creation."""

import re

from server.domain.exceptions import ConflictError, InvalidInputError
from server.models import Category
from server.repositories.category_repository import CategoryRepository

# arXiv codes look like cs.CL, stat.ML, q-bio.NC or astro-ph.
ARXIV_CODE_PATTERN = re.compile(r"^[a-z-]+(\.[A-Za-z-]+)?$")
CATEGORY_NAME_MAX_LENGTH = 50


class CategoryService:
    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def list_categories(self) -> list[Category]:
        return self._categories.list_all()

    def add_category(self, name: str, source_codes: list[str], keywords: list[str]) -> Category:
        clean_name = name.strip()
        clean_codes = _unique_non_empty(source_codes)
        clean_keywords = _unique_non_empty(keywords)

        self._validate(clean_name, clean_codes, clean_keywords)
        if self._categories.find_by_name(clean_name):
            raise ConflictError(f"Category '{clean_name}' already exists.")

        category = Category(name=clean_name, source_codes=clean_codes, keywords=clean_keywords)
        return self._categories.add(category)

    @staticmethod
    def _validate(name: str, codes: list[str], keywords: list[str]) -> None:
        if not name or len(name) > CATEGORY_NAME_MAX_LENGTH:
            raise InvalidInputError(
                f"Category name must be 1-{CATEGORY_NAME_MAX_LENGTH} characters."
            )
        if not codes and not keywords:
            raise InvalidInputError("Give at least one source code or keyword.")
        invalid_codes = [code for code in codes if not ARXIV_CODE_PATTERN.fullmatch(code)]
        if invalid_codes:
            raise InvalidInputError(f"Invalid source code(s): {', '.join(invalid_codes)}.")


def _unique_non_empty(values: list[str]) -> list[str]:
    """Strip values, drop blanks and case-insensitive duplicates, keep the original order."""
    seen: set[str] = set()
    result: list[str] = []
    for value in (item.strip() for item in values):
        if value and value.lower() not in seen:
            seen.add(value.lower())
            result.append(value)
    return result
