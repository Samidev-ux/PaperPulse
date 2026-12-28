"""Admin management of external sources."""

from dataclasses import dataclass

from server.core.encryption import SecretCipher
from server.domain.enums import SourceStatus
from server.domain.exceptions import InvalidInputError, NotFoundError
from server.models import Source
from server.repositories.source_repository import SourceRepository

_URL_SCHEMES = ("http://", "https://")
API_KEY_MAX_LENGTH = 200


@dataclass(frozen=True)
class SourceUpdate:
    """Fields an Admin may change. None means leave unchanged."""

    api_key: str | None = None
    base_url: str | None = None
    is_active: bool | None = None


class SourceService:
    def __init__(self, sources: SourceRepository, cipher: SecretCipher) -> None:
        self._sources = sources
        self._cipher = cipher

    def list_sources(self) -> list[Source]:
        return self._sources.list_all()

    def get_source(self, source_id: int) -> Source:
        source = self._sources.get(source_id)
        if source is None:
            raise NotFoundError(f"Source {source_id} not found.")
        return source

    def update_source(self, source_id: int, update: SourceUpdate) -> Source:
        source = self.get_source(source_id)
        if update.base_url is not None:
            source.base_url = self._validated_url(update.base_url)
        if update.api_key is not None:
            source.api_key = self._cipher.encrypt(self._validated_key(update.api_key))
            source.last_status = SourceStatus.NEVER_RUN
        if update.is_active is not None:
            source.is_active = update.is_active
        if update.is_active:  # reactivating also lifts a circuit-breaker pause
            source.consecutive_failures = 0
            source.paused_until = None
        return self._sources.save(source)

    @staticmethod
    def _validated_key(api_key: str) -> str:
        cleaned = api_key.strip()
        if len(cleaned) > API_KEY_MAX_LENGTH:
            raise InvalidInputError(f"An API key is at most {API_KEY_MAX_LENGTH} characters.")
        return cleaned

    @staticmethod
    def _validated_url(url: str) -> str:
        cleaned = url.strip()
        if not cleaned.startswith(_URL_SCHEMES):
            raise InvalidInputError("Base URL must start with http:// or https://.")
        return cleaned
