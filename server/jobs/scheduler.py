"""Runs a catch-up fetch at startup and one fetch every day."""

from datetime import UTC

from apscheduler.schedulers.background import BackgroundScheduler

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
        self._runner.recover()
        self._scheduler.add_job(self._runner.run_if_free, args=[FetchTrigger.STARTUP])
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

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)
