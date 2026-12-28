"""FastAPI dependencies: one place where services are wired to sessions and the current user."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from server.core.config import Settings
from server.core.database import session_scope
from server.core.encryption import SecretCipher
from server.core.security import TokenClaims, TokenService
from server.domain.enums import Role
from server.domain.exceptions import AuthenticationError, PermissionDeniedError
from server.domain.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PageRequest
from server.domain.ranking import RelevanceWeights
from server.notifications.factory import build_mailer
from server.repositories.category_repository import CategoryRepository
from server.repositories.feedback_repository import FeedbackRepository
from server.repositories.fetch_log_repository import FetchLogRepository
from server.repositories.notification_repository import NotificationRepository
from server.repositories.paper_repository import PaperRepository
from server.repositories.paper_search import PaperSearch
from server.repositories.ranking import RelevanceScorer
from server.repositories.reading_list_repository import ReadingListRepository
from server.repositories.source_repository import SourceRepository
from server.repositories.user_repository import UserRepository
from server.services.auth_service import AuthService, LockoutPolicy
from server.services.category_service import CategoryService
from server.services.email_verification_service import EmailVerificationService
from server.services.feedback_service import FeedbackService
from server.services.fetch_runner import FetchRunner
from server.services.paper_service import PaperService
from server.services.preference_service import PreferenceService
from server.services.reading_list_service import ReadingListService
from server.services.source_service import SourceService


@dataclass(frozen=True)
class AppContext:
    """Long-lived objects shared by all requests, stored on app.state."""

    settings: Settings
    session_factory: sessionmaker[Session]
    token_service: TokenService
    fetch_runner: FetchRunner
    cipher: SecretCipher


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
    settings = context.settings
    lockout = LockoutPolicy(
        attempt_limit=settings.login_attempt_limit,
        duration=timedelta(minutes=settings.login_lock_minutes),
    )
    return AuthService(UserRepository(session), context.token_service, lockout)


def get_source_service(session: SessionDep, context: ContextDep) -> SourceService:
    return SourceService(SourceRepository(session), context.cipher)


def get_category_service(session: SessionDep) -> CategoryService:
    return CategoryService(CategoryRepository(session))


def get_fetch_log_repository(session: SessionDep) -> FetchLogRepository:
    return FetchLogRepository(session)


def get_page_request(
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
) -> PageRequest:
    return PageRequest(page, page_size)


PageDep = Annotated[PageRequest, Depends(get_page_request)]


def get_paper_service(session: SessionDep, context: ContextDep) -> PaperService:
    settings = context.settings
    weights = RelevanceWeights(
        rating=settings.relevance_weight_rating,
        likes=settings.relevance_weight_likes,
        citations=settings.relevance_weight_citations,
        recency=settings.relevance_weight_recency,
    )
    return PaperService(
        papers=PaperRepository(session),
        categories=CategoryRepository(session),
        feedback=FeedbackRepository(session),
        reading_list=ReadingListRepository(session),
        search=PaperSearch(session, RelevanceScorer(weights)),
    )


def get_feedback_service(session: SessionDep) -> FeedbackService:
    return FeedbackService(FeedbackRepository(session), PaperRepository(session))


def get_reading_list_service(session: SessionDep) -> ReadingListService:
    return ReadingListService(ReadingListRepository(session), PaperRepository(session))


def get_notification_repository(session: SessionDep) -> NotificationRepository:
    return NotificationRepository(session)


def get_preference_service(session: SessionDep) -> PreferenceService:
    return PreferenceService(NotificationRepository(session), CategoryRepository(session))


def get_email_verification_service(
    session: SessionDep, context: ContextDep
) -> EmailVerificationService:
    return EmailVerificationService(UserRepository(session), build_mailer(context.settings))
