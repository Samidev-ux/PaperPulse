from dataclasses import dataclass

from server.domain.enums import CategoryMethod


@dataclass(frozen=True)
class CategoryDecision:
    category_id: int | None
    method: CategoryMethod


UNDECIDED = CategoryDecision(category_id=None, method=CategoryMethod.NONE)
