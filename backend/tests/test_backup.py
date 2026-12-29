import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.sample_receipts import CLASSIC_RECEIPT, CONSUM_RECEIPT, make_pdf


def upload(client: TestClient, text: str) -> None:
    files = [("files", ("ticket.pdf", make_pdf(text)))]
    assert client.post("/api/imports", files=files).json()[0]["status"] == "imported"


def restore(client: TestClient, content: bytes) -> tuple[int, str]:
    response = client.post("/api/backup", files={"file": ("copia.db", content)})
    detail = response.json()["detail"] if response.status_code != 204 else ""
    return response.status_code, detail


def edit_backup(content: bytes, path: Path, statement: str) -> bytes:
    path.write_bytes(content)
    connection = sqlite3.connect(path)
    connection.execute(statement)
    connection.commit()
    connection.close()
    return path.read_bytes()


def test_backup_recovers_receipts_and_corrections(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    product = client.get("/api/products").json()[0]
    categories = client.get("/api/categories").json()
    other = next(category["id"] for category in categories if category["key"] == "other")
    client.patch(f"/api/products/{product['id']}", json={"category_id": other})
    before = client.get("/api/products").json()

    response = client.get("/api/backup")
    assert "cestalytics-" in response.headers["content-disposition"]
    client.delete("/api/data")
    upload(client, CONSUM_RECEIPT)

    assert restore(client, response.content) == (204, "")
    # La copia sustituye a lo que hubiera: no se mezclan.
    assert client.get("/api/products").json() == before
    assert len(client.get("/api/receipts").json()) == 1
    upload(client, CONSUM_RECEIPT)


@pytest.mark.parametrize("content", [b"", b"no es una base de datos", make_pdf(CLASSIC_RECEIPT)])
def test_other_files_are_rejected(client: TestClient, content: bytes) -> None:
    upload(client, CLASSIC_RECEIPT)

    status, detail = restore(client, content)
    assert (status, detail) == (422, "Este fichero no es una copia de Cestalytics.")
    assert len(client.get("/api/receipts").json()) == 1


def test_truncated_backup_changes_nothing(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    content = client.get("/api/backup").content

    status, _ = restore(client, content[: len(content) // 2])
    assert status == 422
    assert len(client.get("/api/receipts").json()) == 1


@pytest.mark.parametrize(
    ("statement", "message"),
    [
        ("UPDATE alembic_version SET version_num = '9999'", "versión más nueva"),
        ("CREATE TABLE intrusa (id INTEGER)", "no es una copia"),
        (
            "CREATE TRIGGER intruso AFTER INSERT ON stores BEGIN DELETE FROM receipts; END",
            "no es una copia",
        ),
    ],
)
def test_unexpected_databases_are_rejected(
    client: TestClient, tmp_path: Path, statement: str, message: str
) -> None:
    upload(client, CLASSIC_RECEIPT)
    content = edit_backup(client.get("/api/backup").content, tmp_path / "copia.db", statement)

    status, detail = restore(client, content)
    assert status == 422
    assert message in detail
    assert len(client.get("/api/receipts").json()) == 1
