from pathlib import Path

from fastapi.testclient import TestClient

from server.core.config import Settings
from server.main import create_app


def test_serves_the_built_app_without_hiding_the_api(settings: Settings, tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<title>PaperPulse</title>", encoding="utf-8")
    app = create_app(settings.model_copy(update={"web_build_dir": tmp_path}))
    client = TestClient(app)
    try:
        assert "PaperPulse" in client.get("/").text
        assert "PaperPulse" in client.get("/papers/7").text
        assert client.get("/health").json() == {"status": "OK"}
        assert client.get("/api/nothing").status_code == 404
        assert client.get("/api/papers").status_code == 401
    finally:
        app.state.context.session_factory.kw["bind"].dispose()
