from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.sample_receipts import CLASSIC_RECEIPT, CONSUM_RECEIPT, make_pdf


@pytest.fixture
def both(client: TestClient) -> TestClient:
    """Una compra en cada supermercado."""
    files = [
        ("files", ("mercadona.pdf", make_pdf(CLASSIC_RECEIPT))),
        ("files", ("consum.pdf", make_pdf(CONSUM_RECEIPT))),
    ]
    results = client.post("/api/imports", files=files).json()
    assert [result["status"] for result in results] == ["imported", "imported"]
    return client


def get(client: TestClient, path: str) -> Any:  # noqa: ANN401
    response = client.get(f"/api{path}")
    assert response.status_code == 200
    return response.json()


def test_lists_supermarkets_with_their_receipts(both: TestClient) -> None:
    markets = get(both, "/supermarkets")

    assert [(m["key"], m["has_catalog"], m["receipt_count"]) for m in markets] == [
        ("mercadona", True, 1),
        ("consum", False, 1),
    ]


def test_analyses_can_be_limited_to_one_supermarket(both: TestClient) -> None:
    summary = get(both, "/analytics/summary")
    assert summary["spent_cents"] == 562 + 560
    assert [(item["chain"], item["spent_cents"]) for item in summary["chains"]] == [
        ("mercadona", 562),
        ("consum", 560),
    ]

    assert get(both, "/analytics/summary?chain=consum")["spent_cents"] == 560
    basket = get(both, "/analytics/basket?chain=consum")
    assert sum(category["spent_cents"] for category in basket) == 560
    [store] = get(both, "/stores?chain=consum")
    assert (store["name"], store["address"]) == ("V.Ejemplo", "")


def test_products_of_each_supermarket_are_kept_apart(client: TestClient) -> None:
    same_name = CONSUM_RECEIPT.replace("PAN INVENTADO 250GR", "PAN DE PRUEBA")
    files = [
        ("files", (f"{i}.pdf", make_pdf(t))) for i, t in enumerate([CLASSIC_RECEIPT, same_name])
    ]
    client.post("/api/imports", files=files)
    breads = [p for p in get(client, "/products") if p["raw_names"] == ["PAN DE PRUEBA"]]

    assert {product["chain"] for product in breads} == {"mercadona", "consum"}
    merge = {"source_product_id": breads[1]["id"]}
    assert client.post(f"/api/products/{breads[0]['id']}/merge", json=merge).status_code == 409


def test_store_without_address_is_placed_by_hand(both: TestClient) -> None:
    [store] = get(both, "/stores?chain=consum")
    response = both.post(f"/api/stores/{store['id']}/geocode")
    assert response.status_code == 409
    assert "Sitúala a mano" in response.json()["detail"]

    position = {"lat": 39.5, "lon": -0.4}
    assert both.patch(f"/api/stores/{store['id']}", json=position).json()["lat"] == 39.5


def test_catalog_is_only_for_supermarkets_that_have_it(both: TestClient) -> None:
    product = next(p for p in get(both, "/products") if p["chain"] == "consum")
    response = both.get(f"/api/products/{product['id']}/catalog")

    assert response.status_code == 409
