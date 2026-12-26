"""Shared fixtures. Every test gets its own SQLite file, so tests never share state."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import server.models  # noqa: F401  (registers every table)
from scripts.seed import seed_categories, seed_sources
from server.core.config import Settings
from server.core.database import Base, build_engine, build_session_factory
from server.core.security import TokenService
from server.domain.enums import Role
from server.main import create_app
from server.models import User
from server.repositories.user_repository import UserRepository
from server.services.auth_service import AuthService

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "Admin@12345"
USER_EMAIL = "sami@example.com"
USER_PASSWORD = "StrongPass@123"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        jwt_secret="test-secret-that-is-long-enough-for-hs256",
        # Nothing listens here, so no test can reach a real API.
        arxiv_base_url="http://127.0.0.1:9/unreachable",
        semantic_scholar_base_url="http://127.0.0.1:9/unreachable",
        http_max_retries=0,
        http_min_interval_seconds=0,
        hf_api_token="",  # a developer's .env must not turn AI on
        smtp_port=9,  # nothing listens, so no test sends real email
    )


@pytest.fixture
def session(settings: Settings) -> Iterator[Session]:
    engine = build_engine(settings.database_url)
    Base.metadata.create_all(engine)
    with build_session_factory(engine)() as db_session:
        yield db_session
    engine.dispose()


@pytest.fixture
def token_service(settings: Settings) -> TokenService:
    return TokenService(settings.jwt_secret, settings.jwt_algorithm, settings.jwt_expiry_minutes)


@pytest.fixture
def seeded(session: Session, settings: Settings, token_service: TokenService) -> Session:
    """Database with the default sources, categories, one Admin and one User."""
    seed_sources(session, settings)
    seed_categories(session)
    auth = AuthService(UserRepository(session), token_service)
    auth.register("admin", ADMIN_EMAIL, ADMIN_PASSWORD, role=Role.ADMIN)
    auth.register("sami", USER_EMAIL, USER_PASSWORD)
    for user in (session.get(User, 1), session.get(User, 2)):
        assert user
        user.email_verified = True
    session.commit()
    return session


@pytest.fixture
def app(settings: Settings, seeded: Session) -> Iterator[FastAPI]:
    application = create_app(settings)
    yield application
    application.state.context.session_factory.kw["bind"].dispose()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    return login(client, ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture
def user_headers(client: TestClient) -> dict[str, str]:
    return login(client, USER_EMAIL, USER_PASSWORD)
