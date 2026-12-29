from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings


def test_health_reports_ok(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "desarrollo"}


def test_unknown_host_is_rejected(client: TestClient) -> None:
    response = client.get("/api/health", headers={"Host": "example.com"})

    assert response.status_code == 400


def test_changes_from_another_website_are_rejected(client: TestClient) -> None:
    for origin in ("https://example.com", "null", "http://localhost.example.com"):
        response = client.delete("/api/receipts/1", headers={"Origin": origin})
        assert response.status_code == 403


def test_changes_from_the_app_itself_are_allowed(client: TestClient) -> None:
    response = client.delete("/api/receipts/1", headers={"Origin": "http://localhost:8080"})

    # Supera el control de origen y llega a la ruta, que no encuentra el ticket.
    assert response.status_code == 404


def test_web_and_api_share_the_same_server(tmp_path: Path) -> None:
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text("<h1>Cestalytics</h1>", encoding="utf-8")
    app = create_app(Settings(database_path=tmp_path / "test.db", static_dir=static_dir))
    client = TestClient(app, base_url="http://localhost")

    assert "Cestalytics" in client.get("/").text
    assert client.get("/api/health").json() == {"status": "ok", "version": "desarrollo"}
