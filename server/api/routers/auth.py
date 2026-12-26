from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import (
    CurrentClaims,
    get_auth_service,
    get_email_verification_service,
)
from server.api.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    VerifyEmailRequest,
)
from server.api.schemas.base import MessageResponse
from server.services.auth_service import AuthService
from server.services.email_verification_service import EmailVerificationService

router = APIRouter(prefix="/api/auth", tags=["auth"])

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post("/register", status_code=HTTPStatus.CREATED)
def register(body: RegisterRequest, auth: AuthServiceDep) -> RegisterResponse:
    """Create a User account."""
    user = auth.register(body.username, body.email, body.password)
    return RegisterResponse(user_id=user.id, message="Registration successful")


@router.post("/login")
def login(body: LoginRequest, auth: AuthServiceDep) -> LoginResponse:
    """Return a token for a correct email and password."""
    token, user = auth.login(body.email, body.password)
    return LoginResponse(token=token, role=user.role, username=user.username)


VerificationDep = Annotated[EmailVerificationService, Depends(get_email_verification_service)]


@router.post("/email/code")
def send_email_code(claims: CurrentClaims, verification: VerificationDep) -> MessageResponse:
    """Email yourself a verification code."""
    verification.send_code(claims.user_id)
    return MessageResponse(message="A code was sent to your email.")


@router.post("/email/verify")
def verify_email(
    body: VerifyEmailRequest, claims: CurrentClaims, verification: VerificationDep
) -> MessageResponse:
    """Confirm the code, so alerts can be emailed to you."""
    verification.verify(claims.user_id, body.code)
    return MessageResponse(message="Email verified.")
