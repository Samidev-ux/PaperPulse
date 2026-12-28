"""Domain errors. Services raise these; the API layer maps them to HTTP responses."""


class DomainError(Exception):
    """Base class for every expected, user-facing error."""


class DeliveryError(DomainError):
    """An outside service needed for the request did not accept it."""


class TooManyAttemptsError(DomainError):
    """Sign-in is locked for a while after repeated wrong passwords."""


class NotFoundError(DomainError):
    """The requested record does not exist."""


class ConflictError(DomainError):
    """The request clashes with existing data, such as a duplicate username."""


class InvalidInputError(DomainError):
    """The input breaks a business rule."""


class AuthenticationError(DomainError):
    """Credentials or token are missing, wrong or expired."""


class PermissionDeniedError(DomainError):
    """The user is authenticated but not allowed to do this."""
