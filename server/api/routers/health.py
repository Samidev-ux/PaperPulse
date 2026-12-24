from fastapi import APIRouter

from server.api.schemas.base import ApiModel

router = APIRouter(tags=["health"])


class HealthResponse(ApiModel):
    status: str


@router.get("/health")
def health() -> HealthResponse:
    return HealthResponse(status="OK")
