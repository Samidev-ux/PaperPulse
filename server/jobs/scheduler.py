"""Runs a catch-up fetch at startup and one fetch every day."""

from datetime import UTC

from apscheduler.schedulers.background import BackgroundScheduler

from server.core.clock import utc_now
from server.domain.enums import FetchTrigger
from server.services.fetch_runner import FetchRunner

MISFIRE_GRACE_SECONDS = 3600


class FetchScheduler:
    def __init__(self, runner: FetchRunner, hour: int, minute: int) -> None:
        self._runner = runner
        self._scheduler = BackgroundScheduler(timezone=UTC)
        self._hour = hour
        self._minute = minute

    def start(self) -> None:
        self._scheduler.add_job(self._catch_up)
        self._scheduler.add_job(
            self._runner.run_if_free,
            "cron",
            args=[FetchTrigger.SCHEDULER],
            hour=self._hour,
            minute=self._minute,
            coalesce=True,
            misfire_grace_time=MISFIRE_GRACE_SECONDS,
        )
        self._scheduler.start()

    def _catch_up(self) -> None:
        """Fetch at startup; if the lock is held, try once more when it could have expired.

        A server killed mid-fetch leaves its lock behind for at most one lifetime.
        """
        if not self._runner.run_if_free(FetchTrigger.STARTUP):
            retry_at = utc_now() + self._runner.lock_lifetime
            self._scheduler.add_job(
                self._runner.run_if_free, "date", run_date=retry_at, args=[FetchTrigger.STARTUP]
            )

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)
