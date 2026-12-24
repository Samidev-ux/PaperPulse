from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import CurrentClaims, get_category_service
from server.api.schemas.categories import CategoryResponse
from server.services.category_service import CategoryService

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def list_categories(
    _claims: CurrentClaims,
    categories: Annotated[CategoryService, Depends(get_category_service)],
) -> list[CategoryResponse]:
    return [CategoryResponse.from_category(item) for item in categories.list_categories()]
