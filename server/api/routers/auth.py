from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends

from server.api.dependencies import get_auth_service
from server.api.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse
from server.services.auth_service import AuthService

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
