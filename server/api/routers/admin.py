"""Admin-only endpoints: sources, categories and fetches."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from server.api.dependencies import (
    ContextDep,
    get_category_service,
    get_fetch_log_repository,
    get_source_service,
    require_admin,
)
from server.api.schemas.base import MessageResponse
from server.api.schemas.categories import CategoryCreateRequest, CategoryResponse
from server.api.schemas.fetch import FetchLogResponse
from server.api.schemas.sources import SourceResponse, SourceUpdateRequest
from server.domain.enums import FetchTrigger
from server.domain.exceptions import ConflictError
from server.repositories.fetch_log_repository import FetchLogRepository
from server.services.category_service import CategoryService
from server.services.source_service import SourceService, SourceUpdate

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

SourceServiceDep = Annotated[SourceService, Depends(get_source_service)]
CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]
FetchLogsDep = Annotated[FetchLogRepository, Depends(get_fetch_log_repository)]

DEFAULT_LOG_LIMIT = 20
MAX_LOG_LIMIT = 100


@router.get("/sources")
def list_sources(sources: SourceServiceDep) -> list[SourceResponse]:
    return [SourceResponse.from_source(source) for source in sources.list_sources()]


@router.get("/sources/{source_id}")
def get_source(source_id: int, sources: SourceServiceDep) -> SourceResponse:
    return SourceResponse.from_source(sources.get_source(source_id))


@router.put("/sources/{source_id}")
def update_source(
    source_id: int, body: SourceUpdateRequest, sources: SourceServiceDep
) -> SourceResponse:
    update = SourceUpdate(api_key=body.api_key, base_url=body.base_url, is_active=body.is_active)
    return SourceResponse.from_source(sources.update_source(source_id, update))


@router.post("/categories", status_code=HTTPStatus.CREATED)
def add_category(
    body: CategoryCreateRequest,
    categories: CategoryServiceDep,
    context: ContextDep,
    background_tasks: BackgroundTasks,
) -> CategoryResponse:
    category = categories.add_category(body.name, body.source_codes, body.keywords)
    if category.source_codes:  # backfill; if a fetch is running, the next one covers it
        background_tasks.add_task(
            context.fetch_runner.run_if_free, FetchTrigger.ADMIN, {category.id}
        )
    return CategoryResponse.from_category(category)


@router.post("/fetch", status_code=HTTPStatus.ACCEPTED)
def start_fetch(context: ContextDep, background_tasks: BackgroundTasks) -> MessageResponse:
    token = context.fetch_runner.try_lock(FetchTrigger.ADMIN)
    if token is None:
        raise ConflictError("A fetch is already running.")
    background_tasks.add_task(context.fetch_runner.run, FetchTrigger.ADMIN, token)
    return MessageResponse(message="Fetch started. Check the fetch logs for the result.")


@router.get("/fetch-logs")
def list_fetch_logs(
    fetch_logs: FetchLogsDep,
    limit: Annotated[int, Query(ge=1, le=MAX_LOG_LIMIT)] = DEFAULT_LOG_LIMIT,
) -> list[FetchLogResponse]:
    return [FetchLogResponse.from_log(log) for log in fetch_logs.list_recent(limit)]
