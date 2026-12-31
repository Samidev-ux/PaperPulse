from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import CurrentClaims, PageDep, get_category_service
from server.api.schemas.categories import CategoryResponse
from server.api.schemas.pagination import PageResponse, page_response
from server.domain.pagination import paginate
from server.services.category_service import CategoryService

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def list_categories(
    _claims: CurrentClaims,
    categories: Annotated[CategoryService, Depends(get_category_service)],
    page: PageDep,
) -> PageResponse[CategoryResponse]:
    """List the paper categories."""
    return page_response(
        paginate(categories.list_categories(), page), CategoryResponse.from_category
    )
