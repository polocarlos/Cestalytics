from collections.abc import Callable
from datetime import date
from typing import Any
from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.services.catalog_download import CatalogClient, CatalogDownloadError
from tests.sample_receipts import make_pdf, make_simple_receipt

REVISION = "a" * 40


def make_item(
    item_id: str, name: str, price: str, tax: str = "10.000", size: float = 1.0
) -> dict[str, Any]:
    return {
        "id": item_id,
        "display_name": name,
        "packaging": "Paquete",
        "price_instructions": {
            "unit_price": price,
            "reference_price": price,
            "reference_format": "kg",
            "unit_size": size,
            "size_format": "kg",
            "total_units": None,
            "tax_percentage": tax,
            "approx_size": False,
        },
    }


CATALOG = [
    make_item("1", "Pan de pueblo", "1.20", "4.000"),
    make_item("2", "Taquitos de jamón", "2.65"),
    make_item("3", "Mini taquitos de jamón", "2.65"),
    make_item("4", "Regañá Hacendado", "1.05"),
]


class FakeServer:
    """Sirve un catálogo pequeño y anota las direcciones pedidas."""

    def __init__(self, items: list[dict[str, Any]], revision: str = REVISION) -> None:
        self.items = items
        self.revision = revision
        self.urls: list[str] = []

    def fetch(self, url: str) -> Any:  # noqa: ANN401
        self.urls.append(url)
        if url.endswith("/categories.json"):
            return {"results": [{"name": "Panadería y pastelería", "categories": [{"id": 7}]}]}
        if url.endswith("/categories/7.json"):
            return {"categories": [{"products": self.items}]}
        return {"sha": self.revision, "lastModified": "2026-12-28T06:49:15.000Z"}


def use_server(client: TestClient, fetch: Callable[[str], Any], min_products: int = 1) -> None:
    catalog_client = CatalogClient("https://catalogo.test", fetch, min_products)
    client.app.state.api.state.catalog_client = catalog_client  # type: ignore[attr-defined]


def upload(client: TestClient, *texts: str) -> None:
    files = [("files", (f"{index}.pdf", make_pdf(text))) for index, text in enumerate(texts)]
    assert client.post("/api/imports", files=files).status_code == 200


def find_product_id(client: TestClient, raw_name: str) -> int:
    products = client.get("/api/products").json()
    return next(int(item["id"]) for item in products if raw_name in item["raw_names"])


@pytest.fixture
def server(client: TestClient) -> FakeServer:
    """Tres productos en tickets y un catálogo que los puede reconocer."""
    server = FakeServer(CATALOG)
    use_server(client, server.fetch)
    upload(
        client, make_simple_receipt(1, [("PAN PUEBLO", 120), ("TAQUITO JAMON", 265), ("RARO", 90)])
    )
    return server


def test_catalog_is_empty_until_the_user_asks(client: TestClient, server: FakeServer) -> None:
    assert client.get("/api/catalog").json() is None
    assert server.urls == []


def test_update_matches_the_products(client: TestClient, server: FakeServer) -> None:
    status = client.post("/api/catalog/update").json()
    assert (status["product_count"], status["matched_count"], status["pending_count"]) == (4, 1, 1)
    assert status["published_at"].startswith("2026-12-28")
    # Se pide el catálogo entero: ninguna dirección revela qué se ha comprado.
    assert len(server.urls) == 3

    match = client.get(f"/api/products/{find_product_id(client, 'PAN PUEBLO')}/catalog").json()
    assert (match["product"]["name"], match["source"]) == ("Pan de pueblo", "rule")
    [pending] = client.get("/api/catalog/pending").json()
    assert pending["product_id"] == find_product_id(client, "TAQUITO JAMON")
    assert {item["id"] for item in pending["candidates"]} == {"2", "3"}


def test_same_version_is_not_downloaded_again(client: TestClient, server: FakeServer) -> None:
    client.post("/api/catalog/update")
    server.urls.clear()

    assert client.post("/api/catalog/update").status_code == 200
    assert len(server.urls) == 1


def test_user_decisions_survive_a_new_catalog(client: TestClient, server: FakeServer) -> None:
    client.post("/api/catalog/update")
    ham_url = f"/api/products/{find_product_id(client, 'TAQUITO JAMON')}/catalog"
    bread_url = f"/api/products/{find_product_id(client, 'PAN PUEBLO')}/catalog"
    client.put(ham_url, json={"catalog_id": "3"})
    client.put(bread_url, json={"catalog_id": None})
    assert client.get("/api/catalog/pending").json() == []

    # El producto elegido deja de venderse.
    server.items = [item for item in CATALOG if item["id"] != "3"]
    server.revision = "b" * 40
    client.post("/api/catalog/update")
    ham = client.get(ham_url).json()
    assert (ham["product"]["id"], ham["product"]["is_available"]) == ("3", False)
    assert client.get(bread_url).json()["product"] is None

    restored = client.delete(bread_url).json()
    assert (restored["product"]["id"], restored["source"]) == ("1", "rule")


def test_new_receipts_are_matched_on_import(client: TestClient, server: FakeServer) -> None:
    client.post("/api/catalog/update")
    upload(client, make_simple_receipt(2, [("REGAÑA", 105)]))

    match = client.get(f"/api/products/{find_product_id(client, 'REGAÑA')}/catalog").json()
    assert match["product"]["id"] == "4"


def test_catalog_completes_the_unknown_vat(client: TestClient) -> None:
    # Dos productos del mismo precio, uno al 4 % y otro al 10 %: el ticket no
    # permite saber cuál es cuál.
    vat_lines = ["4% 1,01 0,04", "10% 0,95 0,10"]
    receipt = make_simple_receipt(1, [("PAN PUEBLO", 105), ("REGAÑA", 105)], vat_lines)
    upload(client, receipt.replace("01/01/2026", f"01/01/{date.today().year}"))
    [receipt_id] = [item["id"] for item in client.get("/api/receipts").json()]
    lines = client.get(f"/api/receipts/{receipt_id}").json()["lines"]
    assert [line["vat_source"] for line in lines] == [None, None]

    use_server(client, FakeServer(CATALOG).fetch)
    client.post("/api/catalog/update")
    lines = client.get(f"/api/receipts/{receipt_id}").json()["lines"]
    assert [(line["vat_rate_bp"], line["vat_source"]) for line in lines] == [
        (400, "catalog"),
        (1000, "catalog"),
    ]


def test_failed_download_keeps_the_previous_catalog(client: TestClient, server: FakeServer) -> None:
    before = client.post("/api/catalog/update").json()

    def fail(_url: str) -> Any:  # noqa: ANN401
        raise URLError("sin conexión")

    use_server(client, fail)
    response = client.post("/api/catalog/update")
    assert response.status_code == 502
    assert "Comprueba tu conexión" in response.json()["detail"]

    use_server(client, FakeServer(CATALOG[:1], "b" * 40).fetch, min_products=3)
    assert "incompleto" in client.post("/api/catalog/update").json()["detail"]
    assert client.get("/api/catalog").json() == before


@pytest.mark.parametrize(
    "answer", [{}, {"sha": "../otro", "lastModified": "2026-12-28T06:49:15.000Z"}]
)
def test_unexpected_answers_are_rejected(answer: dict[str, str]) -> None:
    with pytest.raises(CatalogDownloadError, match="formato"):
        CatalogClient("https://catalogo.test", lambda _url: answer).get_latest_version()


def test_search_and_invalid_choices(client: TestClient, server: FakeServer) -> None:
    client.post("/api/catalog/update")
    names = [item["name"] for item in client.get("/api/catalog/search?q=taquitos").json()]
    assert names == ["Taquitos de jamón", "Mini taquitos de jamón"]

    url = f"/api/products/{find_product_id(client, 'RARO')}/catalog"
    assert client.put(url, json={"catalog_id": "999"}).status_code == 404
    assert client.get("/api/products/999/catalog").status_code == 404


def test_deleting_everything_includes_the_catalog(
    client: TestClient, server: FakeServer, engine: Engine
) -> None:
    client.post("/api/catalog/update")
    assert client.delete("/api/data").status_code == 204
    with engine.connect() as connection:
        for table in ("catalog_products", "catalog_matches", "catalog_downloads"):
            assert connection.scalar(text(f"SELECT count(*) FROM {table}")) == 0
