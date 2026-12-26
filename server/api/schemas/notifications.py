from datetime import datetime

from pydantic import Field

from server.api.schemas.base import ApiModel
from server.domain.pagination import MAX_PAGE_SIZE
from server.models import Notification, NotificationPreference


class PreferenceBody(ApiModel):
    category_ids: list[int] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    email_enabled: bool = True

    @classmethod
    def from_preference(cls, preference: NotificationPreference) -> "PreferenceBody":
        return cls(
            category_ids=preference.category_ids,
            keywords=preference.keywords,
            email_enabled=preference.email_enabled,
        )


class PreferenceResponse(PreferenceBody):
    email_verified: bool


class MarkReadRequest(ApiModel):
    notification_ids: list[int] = Field(max_length=MAX_PAGE_SIZE)


class NotificationResponse(ApiModel):
    notification_id: int
    paper_id: int | None
    message: str
    created_at: datetime
    is_read: bool

    @classmethod
    def from_notification(cls, item: Notification) -> "NotificationResponse":
        return cls(
            notification_id=item.id,
            paper_id=item.paper_id,
            message=item.message,
            created_at=item.created_at,
            is_read=item.read_at is not None,
        )
