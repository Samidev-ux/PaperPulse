"""Errors raised when talking to external sources."""


class SourceError(Exception):
    """Base class for every external-source failure."""


class SourceAuthError(SourceError):
    """The source rejected our credentials (401 or 403). Retrying will not help."""


class SourceRequestError(SourceError):
    """The source rejected the request itself (for example 400 or 404). Not retried."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code


class SourceUnavailableError(SourceError):
    """Timeouts, 429 or 5xx responses that were still failing after every retry."""


class SourceParseError(SourceError):
    """The response body could not be read as the expected format."""
