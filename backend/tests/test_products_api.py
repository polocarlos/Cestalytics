from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.sample_receipts import CLASSIC_RECEIPT, REFUND_RECEIPT, make_pdf, make_simple_receipt


def upload(client: TestClient, *texts: str) -> list[int]:
    files = [("files", (f"{index}.pdf", make_pdf(text))) for index, text in enumerate(texts)]
    results = client.post("/api/imports", files=files).json()
    assert {result["status"] for result in results} == {"imported"}
    return [result["receipt"]["id"] for result in results]


def find_product(client: TestClient, raw_name: str) -> dict[str, Any]:
    products: list[dict[str, Any]] = client.get("/api/products").json()
    return next(product for product in products if raw_name in product["raw_names"])


def get_category_id(client: TestClient, key: str) -> int:
    categories = client.get("/api/categories").json()
    return next(int(category["id"]) for category in categories if category["key"] == key)


def test_products_are_classified_on_import(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    product = find_product(client, "PAN DE PRUEBA")

    assert product["display_name"] == "Pan de prueba"
    assert product["category_id"] == get_category_id(client, "bread")
    assert product["category_source"] == "rule"


def test_product_list_includes_every_price(client: TestClient) -> None:
    upload(
        client,
        make_simple_receipt(2, [("PAN DE PRUEBA", 130)]),
        make_simple_receipt(1, [("PAN DE PRUEBA", 120)]),
    )
    product = find_product(client, "PAN DE PRUEBA")

    assert [price["price_cents"] for price in product["prices"]] == [120, 130]
    assert product["prices"] == client.get(f"/api/products/{product['id']}/prices").json()["points"]


def test_refunds_reduce_the_spending(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT, REFUND_RECEIPT)

    assert find_product(client, "TORTITA IMAGINARIA")["spent_cents"] == 0


def test_manual_category_survives_new_imports(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    url = f"/api/products/{find_product(client, 'PAN DE PRUEBA')['id']}"
    other_id = get_category_id(client, "other")

    updated = client.patch(url, json={"category_id": other_id}).json()
    assert (updated["category_id"], updated["category_source"]) == (other_id, "manual")

    upload(client, make_simple_receipt(2, [("PAN DE PRUEBA", 130)]))
    assert find_product(client, "PAN DE PRUEBA")["category_id"] == other_id

    restored = client.patch(url, json={"category_id": None}).json()
    assert restored["category_id"] == get_category_id(client, "bread")


def test_unknown_category_is_rejected(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    url = f"/api/products/{find_product(client, 'PAN DE PRUEBA')['id']}"

    assert client.patch(url, json={"category_id": 9999}).status_code == 404


def test_merge_and_unmerge(client: TestClient) -> None:
    upload(
        client,
        make_simple_receipt(1, [("TOMATE ENSALAD", 200)]),
        make_simple_receipt(2, [("TOMATE ENSALADA", 220)]),
    )
    target_id = find_product(client, "TOMATE ENSALADA")["id"]
    source_id = find_product(client, "TOMATE ENSALAD")["id"]

    merged = client.post(
        f"/api/products/{target_id}/merge", json={"source_product_id": source_id}
    ).json()
    assert sorted(merged["raw_names"]) == ["TOMATE ENSALAD", "TOMATE ENSALADA"]
    assert merged["spent_cents"] == 420
    assert len(client.get(f"/api/products/{target_id}/prices").json()["points"]) == 2

    separated = client.post(
        f"/api/products/{target_id}/unmerge", json={"raw_name": "TOMATE ENSALAD"}
    ).json()
    assert separated["raw_names"] == ["TOMATE ENSALAD"]
    assert separated["spent_cents"] == 200
    assert find_product(client, "TOMATE ENSALADA")["spent_cents"] == 220


def test_impossible_merges_are_rejected(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    product_id = find_product(client, "PAN DE PRUEBA")["id"]
    merge_url = f"/api/products/{product_id}/merge"
    unmerge_url = f"/api/products/{product_id}/unmerge"

    assert client.post(merge_url, json={"source_product_id": product_id}).status_code == 409
    assert client.post(merge_url, json={"source_product_id": 9999}).status_code == 404
    assert client.post(unmerge_url, json={"raw_name": "PAN DE PRUEBA"}).status_code == 409
    assert client.post(unmerge_url, json={"raw_name": "OTRO"}).status_code == 404


def test_variable_trays_show_their_typical_price(client: TestClient) -> None:
    prices = [510, 498, 530, 471, 505]
    receipts = [make_simple_receipt(day, [("BANDEJA", p)]) for day, p in enumerate(prices, 1)]
    upload(client, *receipts)
    product = find_product(client, "BANDEJA")
    assert product["variable_weight"]

    prices_url = f"/api/products/{product['id']}/prices"
    response = client.get(prices_url).json()
    assert [point["price_cents"] for point in response["points"]] == prices
    assert response["typical_price"]["median_cents"] == 505
    assert response["price_change"] is None

    client.patch(f"/api/products/{product['id']}", json={"variable_weight": False})
    assert client.get(prices_url).json()["typical_price"] is None


def test_receipt_lines_explain_their_vat(client: TestClient) -> None:
    [receipt_id] = upload(client, CLASSIC_RECEIPT)
    lines = client.get(f"/api/receipts/{receipt_id}").json()["lines"]
    vat = {line["raw_name"]: (line["vat_rate_bp"], line["vat_source"]) for line in lines}

    assert vat["TORTITA IMAGINARIA"] == (1000, "proven")
    assert vat["BOLSA PLASTICO"] == (2100, "proven")


def test_vat_is_inferred_from_other_receipts(client: TestClient) -> None:
    # Dos productos con el mismo importe y distinto tipo: el ticket no basta.
    ambiguous = make_simple_receipt(
        2,
        [("PAN DUDOSO", 110), ("QUESO DUDOSO", 110)],
        vat_lines=["4% 1,06 0,04", "10% 1,00 0,10"],
    )
    [receipt_id] = upload(client, ambiguous)
    receipt_url = f"/api/receipts/{receipt_id}"
    assert {line["vat_source"] for line in client.get(receipt_url).json()["lines"]} == {None}

    proof = make_simple_receipt(1, [("PAN DUDOSO", 104)], vat_lines=["4% 1,00 0,04"])
    [proof_id] = upload(client, proof)
    lines = client.get(receipt_url).json()["lines"]
    assert [(line["vat_rate_bp"], line["vat_source"]) for line in lines] == [
        (400, "inferred"),
        (1000, "inferred"),
    ]

    # Sin la prueba, la deducción deja de ser válida.
    client.delete(f"/api/receipts/{proof_id}")
    assert {line["vat_source"] for line in client.get(receipt_url).json()["lines"]} == {None}


def test_essential_categories_can_be_changed(client: TestClient) -> None:
    category_url = f"/api/categories/{get_category_id(client, 'breakfast')}"

    assert client.patch(category_url, json={"is_essential": True}).json()["is_essential"]
    assert client.patch("/api/categories/9999", json={"is_essential": True}).status_code == 404


@pytest.mark.parametrize("path", ["/api/products/9999/prices"])
def test_missing_product_returns_404(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404
