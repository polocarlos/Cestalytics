from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.sample_receipts import (
    CLASSIC_RECEIPT,
    NEW_LAYOUT_RECEIPT,
    REDUCED_VAT_RECEIPT,
    REFUND_RECEIPT,
    make_pdf,
    make_simple_receipt,
)

ALL_RECEIPTS = [CLASSIC_RECEIPT, NEW_LAYOUT_RECEIPT, REDUCED_VAT_RECEIPT, REFUND_RECEIPT]


def upload(client: TestClient, texts: list[str]) -> None:
    files = [("files", (f"{index}.pdf", make_pdf(text))) for index, text in enumerate(texts)]
    assert client.post("/api/imports", files=files).status_code == 200


def analyze(client: TestClient, name: str, **period: str) -> Any:  # noqa: ANN401
    response = client.get(f"/api/analytics/{name}", params=period)
    assert response.status_code == 200
    return response.json()


def test_summary_subtracts_refunds_and_counts_purchases(client: TestClient) -> None:
    upload(client, ALL_RECEIPTS)
    summary = analyze(client, "summary")

    assert summary["spent_cents"] == 562 + 570 + 317 - 350
    assert summary["purchase_count"] == 3
    assert summary["average_purchase_cents"] == round((562 + 570 + 317) / 3)
    assert summary["months"] == [
        {"month": "2024-10", "spent_cents": 317, "purchase_count": 1},
        {"month": "2026-02", "spent_cents": 212, "purchase_count": 1},
        {"month": "2026-12", "spent_cents": 570, "purchase_count": 1},
    ]


def test_period_includes_both_ends(client: TestClient) -> None:
    upload(client, ALL_RECEIPTS)

    summary = analyze(client, "summary", start="2026-02-27", end="2026-02-28")
    assert summary["spent_cents"] == 562 - 350
    assert analyze(client, "summary", end="2026-02-27")["spent_cents"] == 317 + 562


def test_receipts_pending_review_do_not_count(client: TestClient) -> None:
    upload(client, [CLASSIC_RECEIPT.replace("1 BOLSA PLASTICO 0,15", "1 SIN IMPORTE")])

    summary = analyze(client, "summary")
    assert summary["spent_cents"] == 0
    assert summary["average_purchase_cents"] is None
    assert summary["needs_review_count"] == 1
    assert analyze(client, "basket") == []


def test_every_analysis_agrees_with_the_database(client: TestClient, engine: Engine) -> None:
    upload(client, ALL_RECEIPTS)
    with engine.connect() as connection:
        expected = connection.scalar(text("SELECT sum(amount_cents) FROM receipt_lines"))

    basket = analyze(client, "basket")
    vat = analyze(client, "vat")
    assert analyze(client, "summary")["spent_cents"] == expected
    assert sum(category["spent_cents"] for category in basket) == expected
    assert sum(sum(category["cents_by_month"].values()) for category in basket) == expected
    assert sum(rate["base_cents"] + rate["tax_cents"] for rate in vat) == expected
    assert analyze(client, "essentials")["spent_cents"] == expected


def test_essentials_follow_the_user_criterion(client: TestClient) -> None:
    upload(client, [make_simple_receipt(1, [("PAN", 100), ("GALLETAS", 200), ("COSA RARA", 50)])])
    essentials = analyze(client, "essentials")
    assert essentials["essential_cents"] == 100
    assert essentials["unclassified_cents"] == 50

    categories = client.get("/api/categories").json()
    pastries = next(category for category in categories if category["key"] == "pastries")
    client.patch(f"/api/categories/{pastries['id']}", json={"is_essential": True})
    assert analyze(client, "essentials")["essential_cents"] == 300


def test_price_changes_need_three_dates(client: TestClient) -> None:
    def make_purchase(day: int, bread: int, milk: int) -> str:
        return make_simple_receipt(day, [("PAN", bread), ("LECHE", milk)])

    upload(client, [make_purchase(1, 100, 200), make_purchase(2, 100, 200)])
    assert analyze(client, "price-changes") == []

    upload(client, [make_purchase(3, 125, 180)])
    changes = analyze(client, "price-changes")
    assert [(change["display_name"], change["percent"]) for change in changes] == [
        ("Pan", 25.0),
        ("Leche", -10.0),
    ]
    assert (changes[0]["first_price_cents"], changes[0]["last_price_cents"]) == (100, 125)


def test_variable_trays_only_appear_with_a_clear_change(client: TestClient) -> None:
    def make_purchases(prices: list[int]) -> list[str]:
        return [make_simple_receipt(d, [("BANDEJA", p)]) for d, p in enumerate(prices, 1)]

    steady = [510, 498, 530, 471, 505, 480, 525, 490, 515, 500]
    upload(client, make_purchases(steady))
    assert analyze(client, "price-changes") == []

    client.delete("/api/data")
    upload(client, make_purchases([510, 498, 530, 501, 505, 710, 698, 730, 701, 705]))
    [change] = analyze(client, "price-changes")
    assert change["percent"] > 30
    assert change["first_price_cents"] is None


def test_csv_can_be_opened_in_a_spreadsheet(client: TestClient) -> None:
    upload(client, [make_simple_receipt(1, [("+PROTEINA", 1234)])])
    response = client.get("/api/export.csv")

    assert response.headers["content-type"].startswith("text/csv")
    text_content = response.content.decode("utf-8-sig")
    [_, row] = text_content.splitlines()
    assert "'+PROTEINA" in row
    assert ";12,34;" in row


def test_delete_all_data(client: TestClient, engine: Engine) -> None:
    upload(client, ALL_RECEIPTS)
    category = client.get("/api/categories").json()[0]
    client.patch(f"/api/categories/{category['id']}", json={"is_essential": True})

    assert client.delete("/api/data").status_code == 204

    with engine.connect() as connection:
        for table in ("receipts", "receipt_lines", "stores", "products", "imported_files"):
            assert connection.scalar(text(f"SELECT count(*) FROM {table}")) == 0
    assert not client.get("/api/categories").json()[0]["is_essential"]
    upload(client, [CLASSIC_RECEIPT])
    assert len(client.get("/api/receipts").json()) == 1
