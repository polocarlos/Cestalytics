from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.db.models import Base, ImportedFile, Receipt, ReceiptLine, ReceiptVat, Store
from tests.sample_receipts import (
    CLASSIC_RECEIPT,
    NEW_LAYOUT_RECEIPT,
    REDUCED_VAT_RECEIPT,
    REFUND_RECEIPT,
    make_pdf,
    make_scanned_pdf,
)

UNBALANCED_RECEIPT = CLASSIC_RECEIPT.replace("1 BOLSA PLASTICO 0,15", "1 LINEA SIN IMPORTE")


def upload(client: TestClient, *files: tuple[str, bytes]) -> list[dict[str, Any]]:
    response = client.post("/api/imports", files=[("files", file) for file in files])
    assert response.status_code == 200
    results: list[dict[str, Any]] = response.json()
    return results


def count_rows(engine: Engine, table: type[Base]) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(table)) or 0


def test_import_and_read_a_receipt(client: TestClient) -> None:
    [result] = upload(client, ("ticket.pdf", make_pdf(CLASSIC_RECEIPT)))
    assert result["status"] == "imported"
    assert result["receipt"]["chain"] == "mercadona"
    assert (result["receipt"]["line_count"], result["receipt"]["total_cents"]) == (4, 562)

    receipt = client.get(f"/api/receipts/{result['receipt']['id']}").json()
    assert receipt["total_cents"] == 562
    assert receipt["purchased_at"] == "2026-02-27T15:44:00"
    assert receipt["store"]["city"] == "VILLAEJEMPLO"
    assert len(receipt["lines"]) == 4
    assert len(receipt["vat"]) == 3
    assert [file["file_name"] for file in receipt["files"]] == ["ticket.pdf"]


def test_receipt_list_shows_the_spending_by_category(client: TestClient) -> None:
    upload(client, ("ticket.pdf", make_pdf(CLASSIC_RECEIPT)))
    [receipt] = client.get("/api/receipts").json()
    amounts = [category["spent_cents"] for category in receipt["categories"]]

    assert receipt["line_count"] == 4
    assert sum(amounts) == receipt["total_cents"]
    assert amounts == sorted(amounts, reverse=True)


def test_a_failed_file_does_not_stop_the_others(client: TestClient) -> None:
    results = upload(
        client,
        ("foto.jpg", b"\xff\xd8\xff"),
        ("escaneado.pdf", make_scanned_pdf()),
        ("carta.pdf", make_pdf("Un documento cualquiera")),
        ("raro.pdf", make_pdf(CLASSIC_RECEIPT.replace("FACTURA", "FRACTURA"))),
        ("ticket.pdf", make_pdf(CLASSIC_RECEIPT)),
    )

    assert [result["status"] for result in results] == [
        "error",
        "scanned",
        "not_recognized",
        "error",
        "imported",
    ]
    assert "escaneado" in results[1]["message"]
    assert len(client.get("/api/receipts").json()) == 1


def test_same_file_with_another_name_is_a_duplicate(client: TestClient) -> None:
    content = make_pdf(CLASSIC_RECEIPT)
    results = upload(
        client, ("original.pdf", content), ("copia.pdf", content), ("copia.pdf", content)
    )

    assert [result["status"] for result in results] == ["imported", "duplicate", "duplicate"]
    assert "original.pdf" in results[1]["message"]
    receipt = client.get(f"/api/receipts/{results[0]['receipt']['id']}").json()
    assert [file["file_name"] for file in receipt["files"]] == ["original.pdf", "copia.pdf"]


def test_same_receipt_in_another_pdf_is_a_duplicate(client: TestClient) -> None:
    results = upload(
        client,
        ("ticket.pdf", make_pdf(CLASSIC_RECEIPT)),
        ("ticket.pdf", make_pdf(CLASSIC_RECEIPT, comment="otra descarga")),
    )

    assert results[1]["status"] == "duplicate"
    assert len(client.get("/api/receipts").json()) == 1


def test_different_receipts_with_the_same_name_are_kept(client: TestClient) -> None:
    second_purchase = CLASSIC_RECEIPT.replace("9999-020-100001", "9999-020-100002")
    results = upload(
        client,
        ("ticket.pdf", make_pdf(CLASSIC_RECEIPT)),
        ("ticket.pdf", make_pdf(second_purchase)),
    )

    assert [result["status"] for result in results] == ["imported", "imported"]


def test_receipts_are_listed_from_newest_to_oldest(client: TestClient) -> None:
    texts = [CLASSIC_RECEIPT, REDUCED_VAT_RECEIPT, NEW_LAYOUT_RECEIPT, REFUND_RECEIPT]
    upload(client, *[(f"{index}.pdf", make_pdf(text)) for index, text in enumerate(texts)])

    totals = [receipt["total_cents"] for receipt in client.get("/api/receipts").json()]
    assert totals == [570, -350, 562, 317]


@pytest.mark.parametrize("newest_first", [True, False])
def test_store_keeps_its_most_recent_address(client: TestClient, newest_first: bool) -> None:
    files = [("viejo.pdf", make_pdf(CLASSIC_RECEIPT)), ("nuevo.pdf", make_pdf(NEW_LAYOUT_RECEIPT))]
    upload(client, *(reversed(files) if newest_first else files))

    stores = [receipt["store"] for receipt in client.get("/api/receipts").json()]
    assert stores[0] == stores[1]
    assert stores[0]["address"] == "AV INVENTADA, 12"


def test_unbalanced_receipt_waits_for_review(client: TestClient) -> None:
    [result] = upload(client, ("ticket.pdf", make_pdf(UNBALANCED_RECEIPT)))
    assert result["status"] == "needs_review"
    assert result["unrecognized_lines"] == ["1 LINEA SIN IMPORTE"]

    accept_url = f"/api/receipts/{result['receipt']['id']}/accept"
    assert client.post(accept_url).json()["status"] == "accepted"
    assert client.post(accept_url).status_code == 409


def test_deleted_receipt_can_be_uploaded_again(client: TestClient, engine: Engine) -> None:
    file = ("ticket.pdf", make_pdf(CLASSIC_RECEIPT))
    [result] = upload(client, file)

    assert client.delete(f"/api/receipts/{result['receipt']['id']}").status_code == 204
    for table in (Receipt, ReceiptLine, ReceiptVat, ImportedFile):
        assert count_rows(engine, table) == 0
    assert count_rows(engine, Store) == 1

    [second_result] = upload(client, file)
    assert second_result["status"] == "imported"


def test_missing_receipt_returns_404(client: TestClient) -> None:
    assert client.get("/api/receipts/99").status_code == 404
