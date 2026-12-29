from pathlib import Path

import pytest

LAUNCHERS = sorted((Path(__file__).parents[2] / "instalacion" / "windows").glob("*.cmd"))


@pytest.mark.parametrize("path", LAUNCHERS, ids=lambda path: path.stem)
def test_windows_launchers_can_be_read_by_windows(path: Path) -> None:
    content = path.read_bytes()

    # Con acentos o con saltos de línea de Linux, Windows se salta letras.
    assert content.isascii()
    assert content.count(b"\n") == content.count(b"\r\n") > 0


def test_there_is_something_to_check() -> None:
    assert len(LAUNCHERS) == 3
