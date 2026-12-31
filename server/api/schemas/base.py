from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer
from pydantic.alias_generators import to_camel

from server.core.clock import as_utc


class ApiModel(BaseModel):
    """Base for request and response bodies: snake_case in Python, camelCase in JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    @field_serializer("*", when_used="json")
    def _utc_datetimes(self, value: object) -> object:
        """Always send times as UTC with an offset, whatever the database returned."""
        return as_utc(value).isoformat() if isinstance(value, datetime) else value


class MessageResponse(ApiModel):
    message: str
