"""Application factory. Run with:  uvicorn server.main:create_app --factory --reload"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from server.api.dependencies import AppContext
from server.api.error_handlers import register_error_handlers
from server.api.routers import (
    admin,
    auth,
    categories,
    health,
    notifications,
    papers,
    reading_list,
)
from server.api.web_app import mount_web_app
from server.core.config import Settings, get_settings
from server.core.database import build_engine, build_session_factory
from server.core.encryption import SecretCipher
from server.core.logging_config import configure_logging
from server.core.security import TokenService
from server.jobs.scheduler import FetchScheduler
from server.services.fetch_runner import FetchRunner

APP_TITLE = "PaperPulse API"
APP_VERSION = "0.1.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()

    session_factory = build_session_factory(build_engine(settings.database_url))
    fetch_runner = FetchRunner(session_factory, settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        scheduler = FetchScheduler(
            fetch_runner, settings.fetch_schedule_hour, settings.fetch_schedule_minute
        )
        if not settings.scheduler_enabled:
            yield
            return
        scheduler.start()
        try:
            yield
        finally:
            scheduler.stop()

    app = FastAPI(title=APP_TITLE, version=APP_VERSION, lifespan=lifespan)
    app.state.context = AppContext(
        settings=settings,
        session_factory=session_factory,
        token_service=TokenService(
            settings.jwt_secret, settings.jwt_algorithm, settings.jwt_expiry_minutes
        ),
        fetch_runner=fetch_runner,
        cipher=SecretCipher(settings.jwt_secret),
    )

    register_error_handlers(app)
    routers = (health, auth, categories, papers, reading_list, notifications, admin)
    for module in routers:
        app.include_router(module.router)
    mount_web_app(app, settings.web_build_dir)
    return app
