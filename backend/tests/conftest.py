from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.main import create_app
from app.settings import Settings


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """La aplicación completa, con una base de datos vacía."""
    app = create_app(Settings(database_path=tmp_path / "test.db", static_dir=None))
    with TestClient(app, base_url="http://localhost") as test_client:
        yield test_client


@pytest.fixture
def engine(client: TestClient) -> Engine:
    """La base de datos que usa el cliente de pruebas."""
    app = client.app
    result = app.state.api.state.engine  # type: ignore[attr-defined]
    assert isinstance(result, Engine)
    return result
