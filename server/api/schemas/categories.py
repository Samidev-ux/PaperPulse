from pydantic import Field

from server.api.schemas.base import ApiModel
from server.models import Category


class CategoryCreateRequest(ApiModel):
    name: str
    source_codes: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class CategoryResponse(ApiModel):
    category_id: int
    name: str
    source_codes: list[str]
    keywords: list[str]

    @classmethod
    def from_category(cls, category: Category) -> "CategoryResponse":
        return cls(
            category_id=category.id,
            name=category.name,
            source_codes=category.source_codes,
            keywords=category.keywords,
        )
