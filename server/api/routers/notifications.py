"""A user's own alerts and alert settings."""

from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import (
    CurrentClaims,
    PageDep,
    get_notification_repository,
    get_preference_service,
)
from server.api.schemas.notifications import NotificationResponse, PreferenceBody
from server.api.schemas.pagination import PageResponse, page_response
from server.repositories.notification_repository import NotificationRepository
from server.services.preference_service import PreferenceService

router = APIRouter(prefix="/api/notifications", tags=["notifications"])

PreferencesDep = Annotated[PreferenceService, Depends(get_preference_service)]
NotificationsDep = Annotated[NotificationRepository, Depends(get_notification_repository)]


@router.get("")
def list_notifications(
    claims: CurrentClaims, notifications: NotificationsDep, page: PageDep
) -> PageResponse[NotificationResponse]:
    """List your alerts, newest first."""
    found = notifications.list_for_user(claims.user_id, page)
    return page_response(found, NotificationResponse.from_notification)


@router.get("/preferences")
def get_preferences(claims: CurrentClaims, preferences: PreferencesDep) -> PreferenceBody:
    """Show your alert settings."""
    return PreferenceBody.from_preference(preferences.get(claims.user_id))


@router.put("/preferences")
def update_preferences(
    body: PreferenceBody, claims: CurrentClaims, preferences: PreferencesDep
) -> PreferenceBody:
    """Replace your alert settings."""
    saved = preferences.update(claims.user_id, body.category_ids, body.keywords, body.email_enabled)
    return PreferenceBody.from_preference(saved)
