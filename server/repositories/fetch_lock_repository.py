import uuid
from datetime import timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, Update, or_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.domain.enums import FetchTrigger
from server.models import FetchLock
from server.models.fetch_lock import LOCK_ROW_ID


class FetchLockRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def acquire(self, trigger: FetchTrigger, lifetime: timedelta) -> str | None:
        """Take the lock if it is free or expired. Returns the owner token, or None."""
        self._ensure_row()
        token = uuid.uuid4().hex
        now = utc_now()
        statement = (
            update(FetchLock)
            .where(
                FetchLock.id == LOCK_ROW_ID,
                or_(FetchLock.is_locked.is_(False), FetchLock.expires_at < now),
            )
            .values(
                is_locked=True,
                locked_by=trigger,
                owner_token=token,
                locked_at=now,
                expires_at=now + lifetime,
            )
        )
        return token if self._changed_row(statement) else None

    def renew(self, token: str, lifetime: timedelta) -> bool:
        """Push the expiry forward. False means another fetch has taken the lock over."""
        statement = (
            update(FetchLock)
            .where(FetchLock.owner_token == token)
            .values(expires_at=utc_now() + lifetime)
        )
        return self._changed_row(statement)

    def release(self, token: str) -> None:
        statement = (
            update(FetchLock)
            .where(FetchLock.owner_token == token)
            .values(is_locked=False, owner_token=None)
        )
        self._changed_row(statement)

    def force_release(self) -> None:
        self._changed_row(update(FetchLock).values(is_locked=False, owner_token=None))

    def _changed_row(self, statement: Update) -> bool:
        result = cast(CursorResult[Any], self._session.execute(statement))
        self._session.commit()
        return result.rowcount == 1

    def _ensure_row(self) -> None:
        if self._session.get(FetchLock, LOCK_ROW_ID) is not None:
            return
        self._session.add(FetchLock(id=LOCK_ROW_ID, is_locked=False))
        try:
            self._session.commit()
        except IntegrityError:  # another process created it first
            self._session.rollback()
