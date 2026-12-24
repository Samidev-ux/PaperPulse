"""Application factory. Run with:  uvicorn server.main:create_app --factory --reload"""

from fastapi import FastAPI

from server.api.dependencies import AppContext
from server.api.error_handlers import register_error_handlers
from server.api.routers import admin, auth, categories, health
from server.core.config import Settings, get_settings
from server.core.database import build_engine, build_session_factory
from server.core.logging_config import configure_logging
from server.core.security import TokenService
from server.services.fetch_runner import FetchRunner

APP_TITLE = "PaperPulse API"
APP_VERSION = "0.1.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()

    session_factory = build_session_factory(build_engine(settings.database_url))
    app = FastAPI(title=APP_TITLE, version=APP_VERSION)
    app.state.context = AppContext(
        settings=settings,
        session_factory=session_factory,
        token_service=TokenService(
            settings.jwt_secret, settings.jwt_algorithm, settings.jwt_expiry_minutes
        ),
        fetch_runner=FetchRunner(session_factory, settings),
    )

    register_error_handlers(app)
    for router in (health.router, auth.router, categories.router, admin.router):
        app.include_router(router)
    return app
