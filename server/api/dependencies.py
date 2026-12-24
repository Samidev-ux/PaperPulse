"""FastAPI dependencies: one place where services are wired to sessions and the current user."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from server.core.config import Settings
from server.core.database import session_scope
from server.core.security import TokenClaims, TokenService
from server.domain.enums import Role
from server.domain.exceptions import AuthenticationError, PermissionDeniedError
from server.repositories.category_repository import CategoryRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.source_repository import SourceRepository
from server.repositories.user_repository import UserRepository
from server.services.auth_service import AuthService
from server.services.category_service import CategoryService
from server.services.fetch_runner import FetchRunner
from server.services.source_service import SourceService


@dataclass(frozen=True)
class AppContext:
    """Long-lived objects shared by all requests, stored on app.state."""

    settings: Settings
    session_factory: sessionmaker[Session]
    token_service: TokenService
    fetch_runner: FetchRunner


def get_context(request: Request) -> AppContext:
    context: AppContext = request.app.state.context
    return context


ContextDep = Annotated[AppContext, Depends(get_context)]


def get_session(context: ContextDep) -> Iterator[Session]:
    yield from session_scope(context.session_factory)


SessionDep = Annotated[Session, Depends(get_session)]

_bearer = HTTPBearer(auto_error=False)


def get_current_claims(
    context: ContextDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> TokenClaims:
    if credentials is None:
        raise AuthenticationError("Please log in first.")
    return context.token_service.verify(credentials.credentials)


CurrentClaims = Annotated[TokenClaims, Depends(get_current_claims)]


def require_admin(claims: CurrentClaims) -> TokenClaims:
    if claims.role != Role.ADMIN:
        raise PermissionDeniedError("Admin access is required.")
    return claims


def get_auth_service(session: SessionDep, context: ContextDep) -> AuthService:
    return AuthService(UserRepository(session), context.token_service)


def get_source_service(session: SessionDep) -> SourceService:
    return SourceService(SourceRepository(session))


def get_category_service(session: SessionDep) -> CategoryService:
    return CategoryService(CategoryRepository(session))


def get_fetch_log_repository(session: SessionDep) -> FetchLogRepository:
    return FetchLogRepository(session)
