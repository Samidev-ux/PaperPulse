"""CI check that the main queries run on PostgreSQL, after the seed scripts."""

from datetime import timedelta

from fastapi.testclient import TestClient

from server.core.config import get_settings
from server.core.database import build_engine, build_session_factory
from server.domain.enums import FetchTrigger
from server.main import create_app
from server.repositories.fetch_lock_repository import FetchLockRepository


def main() -> None:
    settings = get_settings()
    client = TestClient(create_app(settings))
    login = {"email": settings.seed_admin_email, "password": settings.seed_admin_password}
    token = client.post("/api/auth/login", json=login).raise_for_status().json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"

    found = client.get("/api/papers", params={"q": "AGENTS", "sort": "top_rated"})
    paper_id = found.raise_for_status().json()["items"][0]["paperId"]
    paper = f"/api/papers/{paper_id}"
    client.put(f"{paper}/rating", json={"stars": 5}).raise_for_status()
    client.put(f"{paper}/reaction", json={"kind": "LIKE"}).raise_for_status()
    client.post("/api/reading-list", json={"paperId": paper_id}).raise_for_status()
    for url in (
        paper,
        "/api/papers",
        "/api/reading-list",
        "/api/notifications",
        "/api/admin/fetch-logs",
    ):
        client.get(url).raise_for_status()

    with build_session_factory(build_engine(settings.database_url))() as session:
        lock = FetchLockRepository(session)
        token_held = lock.acquire(FetchTrigger.ADMIN, timedelta(minutes=1))
        assert token_held and lock.acquire(FetchTrigger.ADMIN, timedelta(minutes=1)) is None
        lock.release(token_held)


if __name__ == "__main__":
    main()
