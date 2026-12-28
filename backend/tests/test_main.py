from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings


def create_client(static_dir: Path | None = None, host: str = "localhost") -> TestClient:
    app = create_app(Settings(static_dir=static_dir))
    return TestClient(app, base_url=f"http://{host}")


def test_health_reports_ok() -> None:
    response = create_client().get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_host_is_rejected() -> None:
    response = create_client(host="example.com").get("/api/health")

    assert response.status_code == 400


def test_web_and_api_share_the_same_server(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<h1>Cestalytics</h1>", encoding="utf-8")
    client = create_client(static_dir=tmp_path)

    assert "Cestalytics" in client.get("/").text
    assert client.get("/api/health").json() == {"status": "ok"}
