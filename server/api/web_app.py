"""Serves the built web frontend from the same address as the API."""

from http import HTTPStatus
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

INDEX_FILE = "index.html"
API_PREFIX = "/api/"


class SinglePageApp(StaticFiles):
    """Unknown addresses get the app's page, so reloading a screen such as /papers works."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != HTTPStatus.NOT_FOUND or scope["path"].startswith(API_PREFIX):
                raise
            return await super().get_response(INDEX_FILE, scope)


def mount_web_app(app: FastAPI, build_dir: Path) -> None:
    """Call after the API routers. Does nothing until the frontend has been built."""
    if (build_dir / INDEX_FILE).is_file():
        app.mount("/", SinglePageApp(directory=build_dir, html=True), name="web")
