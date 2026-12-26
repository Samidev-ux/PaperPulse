"""Records how a fetch from a source went, and pauses a source that keeps failing."""

import logging
from dataclasses import dataclass
from datetime import timedelta

from server.core.clock import utc_now
from server.domain.enums import SourceStatus
from server.models import Source

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CircuitBreakerPolicy:
    failure_limit: int = 5
    pause: timedelta = timedelta(hours=6)


def record_outcome(source: Source, status: SourceStatus, policy: CircuitBreakerPolicy) -> None:
    """Update the source's status. The caller saves it."""
    source.last_status = status
    source.last_accessed_at = utc_now()
    if status == SourceStatus.OK:
        source.consecutive_failures = 0
        return
    source.consecutive_failures += 1
    if source.consecutive_failures >= policy.failure_limit:
        source.paused_until = utc_now() + policy.pause
        source.consecutive_failures = 0
        logger.error("%s paused until %s", source.name, source.paused_until.isoformat())
