"""Maps domain errors to HTTP responses with one consistent body: {"error": "..."}."""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from server.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    DeliveryError,
    DomainError,
    InvalidInputError,
    NotFoundError,
    PermissionDeniedError,
    TooManyAttemptsError,
)

_STATUS_BY_ERROR: dict[type[DomainError], HTTPStatus] = {
    NotFoundError: HTTPStatus.NOT_FOUND,
    DeliveryError: HTTPStatus.SERVICE_UNAVAILABLE,
    ConflictError: HTTPStatus.CONFLICT,
    InvalidInputError: HTTPStatus.UNPROCESSABLE_ENTITY,
    AuthenticationError: HTTPStatus.UNAUTHORIZED,
    PermissionDeniedError: HTTPStatus.FORBIDDEN,
    TooManyAttemptsError: HTTPStatus.TOO_MANY_REQUESTS,
}
_DEFAULT_VALIDATION_MESSAGE = "Invalid request."


def error_body(message: str) -> dict[str, str]:
    return {"error": message}


async def _handle_domain_error(_request: Request, error: Exception) -> JSONResponse:
    status = next(
        (code for kind, code in _STATUS_BY_ERROR.items() if isinstance(error, kind)),
        HTTPStatus.BAD_REQUEST,
    )
    return JSONResponse(status_code=status, content=error_body(str(error)))


async def _handle_validation_error(_request: Request, error: Exception) -> JSONResponse:
    """Report the first problem in plain words, for example 'email: value is not a valid email'."""
    message = _DEFAULT_VALIDATION_MESSAGE
    if isinstance(error, RequestValidationError) and error.errors():
        first = error.errors()[0]
        field = ".".join(str(part) for part in first.get("loc", ())[1:])
        message = f"{field}: {first.get('msg', message)}" if field else first.get("msg", message)
    return JSONResponse(status_code=HTTPStatus.UNPROCESSABLE_ENTITY, content=error_body(message))


async def _handle_duplicate(_request: Request, _error: Exception) -> JSONResponse:
    """Two identical requests at once: the database's unique rules stop the second."""
    message = "That was already saved. Refresh and try again."
    return JSONResponse(status_code=HTTPStatus.CONFLICT, content=error_body(message))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _handle_domain_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(IntegrityError, _handle_duplicate)
