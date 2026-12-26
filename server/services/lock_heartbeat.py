"""Keeps the fetch lock alive while a fetch runs, however long one step takes."""

import logging
import threading
from datetime import timedelta
from types import TracebackType

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from server.repositories.fetch_lock_repository import FetchLockRepository
from server.sources.errors import SourceUnavailableError

logger = logging.getLogger(__name__)

RENEWALS_PER_LIFETIME = 3


class LockHeartbeat:
    """Renews the lock from a background thread for as long as the `with` block runs.

    A process that dies stops renewing, so its lock is free again after one lifetime.
    """

    def __init__(
        self, session_factory: sessionmaker[Session], token: str, lifetime: timedelta
    ) -> None:
        self._session_factory = session_factory
        self._token = token
        self._lifetime = lifetime
        self._stopped = threading.Event()
        self._lost = threading.Event()
        self._thread = threading.Thread(target=self._keep_renewing, daemon=True)

    def __enter__(self) -> "LockHeartbeat":
        self._thread.start()
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._stopped.set()
        self._thread.join()

    def check(self) -> None:
        """Stop the fetch if another one has taken the lock."""
        if self._lost.is_set():
            raise SourceUnavailableError("The fetch lock was taken over.")

    def _keep_renewing(self) -> None:
        interval = self._lifetime.total_seconds() / RENEWALS_PER_LIFETIME
        while not self._stopped.wait(interval):
            try:
                with self._session_factory() as session:
                    if not FetchLockRepository(session).renew(self._token, self._lifetime):
                        self._lost.set()
                        return
            except SQLAlchemyError as error:  # try again at the next beat
                logger.warning("Could not renew the fetch lock: %s", error)
