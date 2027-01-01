import asyncio
import json
import socket
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from starlette.types import Message, Receive, Scope, Send

from app.desktop import main, server


@pytest.fixture
def listener(monkeypatch: pytest.MonkeyPatch) -> socket.socket:
    """Un puerto libre, que el programa usa en lugar del suyo."""
    listener = server.claim_port(0)
    assert listener is not None
    use_port(monkeypatch, listener.getsockname()[1])
    return listener


@pytest.fixture
def url(listener: socket.socket) -> str:
    return f"http://127.0.0.1:{listener.getsockname()[1]}"


@pytest.fixture
def running_server(tmp_path: Path, listener: socket.socket) -> Iterator[server.LocalServer]:
    """Una Cestalytics abierta."""
    local_server = server.LocalServer(tmp_path, listener)
    local_server.start()
    yield local_server
    local_server.stop()


@pytest.fixture
def errors(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Mensajes de error que se habrían mostrado."""
    messages: list[str] = []
    monkeypatch.setattr(main, "show_error", messages.append)
    return messages


def use_port(monkeypatch: pytest.MonkeyPatch, port: int) -> None:
    monkeypatch.setattr(main, "PORT", port)
    monkeypatch.setattr(main, "URL", f"http://127.0.0.1:{port}")


def test_the_port_can_only_be_claimed_once() -> None:
    first = server.claim_port(0)
    assert first is not None
    with first:
        assert server.claim_port(first.getsockname()[1]) is None


def test_the_port_is_only_open_to_this_computer() -> None:
    listener = server.claim_port(0)
    assert listener is not None
    with listener:
        assert listener.getsockname()[0] == "127.0.0.1"


def test_data_is_kept_in_the_user_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert main.get_data_dir() == tmp_path / "Cestalytics"


def test_the_server_starts_answers_and_stops(running_server: server.LocalServer, url: str) -> None:
    assert server.is_cestalytics(url)

    running_server.stop()
    assert not running_server.is_running
    assert not server.is_cestalytics(url)


def test_opening_it_twice_shows_the_first_one(
    running_server: server.LocalServer, errors: list[str]
) -> None:
    shown: list[bool] = []
    running_server.on_show_request = lambda: shown.append(True)

    assert main.claim_port_or_show_running() is None
    assert shown == [True]
    assert errors == []


def test_other_websites_cannot_show_the_window(
    running_server: server.LocalServer, url: str
) -> None:
    shown: list[bool] = []
    running_server.on_show_request = lambda: shown.append(True)

    # Un formulario de otra web puede llegar hasta aquí, pero sin la cabecera propia.
    request = urllib.request.Request(url + server.SHOW_PATH, method="POST")
    with pytest.raises(urllib.error.HTTPError, match="403"):
        urllib.request.urlopen(request)
    assert shown == []


def test_an_older_version_must_be_closed_first(
    monkeypatch: pytest.MonkeyPatch, errors: list[str]
) -> None:
    class OldVersion(BaseHTTPRequestHandler):
        """Como la 1.0.0: indica que está en marcha, pero no sabe mostrarse."""

        def do_GET(self) -> None:  # noqa: N802
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())

        def log_message(self, format: str, *args: object) -> None:
            pass

    with HTTPServer(("127.0.0.1", 0), OldVersion) as old_version:
        use_port(monkeypatch, old_version.server_port)
        threading.Thread(target=old_version.serve_forever, daemon=True).start()
        assert main.claim_port_or_show_running() is None
        old_version.shutdown()

    assert len(errors) == 1
    assert "versión anterior" in errors[0]


def test_it_waits_for_the_previous_one_to_close(listener: socket.socket, errors: list[str]) -> None:
    threading.Timer(0.2, listener.close).start()

    new_listener = main.claim_port_or_show_running()
    assert new_listener is not None
    new_listener.close()
    assert errors == []


@pytest.mark.parametrize(
    ("method", "path", "is_import"),
    [
        ("POST", "/api/imports", True),
        ("POST", "/demo-api/imports", True),
        ("GET", "/api/receipts", False),
        ("POST", "/api/catalog/update", False),
    ],
)
def test_it_knows_when_receipts_are_being_imported(method: str, path: str, is_import: bool) -> None:
    states: list[bool] = []

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        states.append(monitor.is_importing)
        # Un error durante la subida tampoco debe dejarla como pendiente.
        raise ConnectionError

    async def receive() -> Message:
        return {}

    async def send(message: Message) -> None:
        pass

    monitor = server.ImportMonitor(app)
    with pytest.raises(ConnectionError):
        asyncio.run(monitor({"type": "http", "method": method, "path": path}, receive, send))

    assert states == [is_import]
    assert not monitor.is_importing
