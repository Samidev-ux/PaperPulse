from pydantic import EmailStr

from server.api.schemas.base import ApiModel
from server.domain.enums import Role


class RegisterRequest(ApiModel):
    username: str
    email: EmailStr
    password: str


class RegisterResponse(ApiModel):
    user_id: int
    message: str


class LoginRequest(ApiModel):
    email: EmailStr
    password: str


class LoginResponse(ApiModel):
    token: str
    role: Role
    username: str


class VerifyEmailRequest(ApiModel):
    code: str
