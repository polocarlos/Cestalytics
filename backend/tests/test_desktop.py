import time
from pathlib import Path

import pytest

from app import desktop


def test_the_port_can_only_be_claimed_once() -> None:
    first = desktop.claim_port(0)
    assert first is not None
    with first:
        assert desktop.claim_port(first.getsockname()[1]) is None


def test_the_port_is_only_open_to_this_computer() -> None:
    listener = desktop.claim_port(0)
    assert listener is not None
    with listener:
        assert listener.getsockname()[0] == "127.0.0.1"


def test_data_is_kept_in_the_user_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert desktop.get_data_dir() == tmp_path / "Cestalytics"


def test_the_server_starts_answers_and_stops(tmp_path: Path) -> None:
    listener = desktop.claim_port(0)
    assert listener is not None
    url = f"http://127.0.0.1:{listener.getsockname()[1]}"
    server = desktop.LocalServer(tmp_path, listener)

    server.start()
    while server.is_running and not server.is_ready:
        time.sleep(0.05)
    assert desktop.is_cestalytics(url)

    server.stop()
    assert not server.is_running
    assert not desktop.is_cestalytics(url)
