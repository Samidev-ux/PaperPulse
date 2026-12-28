from datetime import datetime

from server.api.schemas.base import ApiModel
from server.core.encryption import SecretCipher
from server.domain.enums import SourceKind, SourceStatus
from server.models import Source

MASK = "****"
VISIBLE_KEY_CHARACTERS = 4


def mask_api_key(api_key: str) -> str:
    """Show only the last few characters, so a key is never displayed in full."""
    if not api_key:
        return ""
    if len(api_key) <= VISIBLE_KEY_CHARACTERS:
        return MASK
    return MASK + api_key[-VISIBLE_KEY_CHARACTERS:]


class SourceResponse(ApiModel):
    source_id: int
    name: str
    kind: SourceKind
    base_url: str
    api_key: str
    is_active: bool
    last_status: SourceStatus
    last_accessed_at: datetime | None
    paused_until: datetime | None

    @classmethod
    def from_source(cls, source: Source, cipher: SecretCipher) -> "SourceResponse":
        return cls(
            source_id=source.id,
            name=source.name,
            kind=source.kind,
            base_url=source.base_url,
            api_key=mask_api_key(cipher.decrypt(source.api_key)),
            is_active=source.is_active,
            last_status=source.last_status,
            last_accessed_at=source.last_accessed_at,
            paused_until=source.paused_until,
        )


class SourceUpdateRequest(ApiModel):
    api_key: str | None = None
    base_url: str | None = None
    is_active: bool | None = None
