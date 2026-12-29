from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.demo.generator import generate_receipts
from app.main import create_app
from app.parsers.registry import find_parser
from app.settings import Settings
from tests.sample_receipts import CLASSIC_RECEIPT, make_pdf

TODAY = date(2026, 12, 28)


@pytest.fixture(scope="module")
def demo_client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    """La aplicación con un ticket propio y la demo cargada."""
    database_path = tmp_path_factory.mktemp("demo") / "test.db"
    app = create_app(Settings(database_path=database_path, static_dir=None))
    with TestClient(app, base_url="http://localhost") as client:
        files = [("files", ("propio.pdf", make_pdf(CLASSIC_RECEIPT)))]
        client.post("/api/imports", files=files)
        assert client.post("/demo-api/reload").status_code == 204
        yield client


def test_generated_receipts_are_valid_and_repeatable() -> None:
    texts = generate_receipts(TODAY)
    parsers = [find_parser(text) for text in texts]
    receipts = [parser.parse(text) for parser, text in zip(parsers, texts, strict=True) if parser]

    assert texts == generate_receipts(TODAY)
    assert len(receipts) == len(texts)
    assert {receipt.store.chain for receipt in receipts} == {"mercadona", "consum"}
    assert len({receipt.receipt_number for receipt in receipts}) == len(receipts)
    assert all(receipt.lines_match_total and receipt.vat_matches_total for receipt in receipts)
    assert not any(receipt.unrecognized_lines for receipt in receipts)
    assert max(receipt.purchased_at.date() for receipt in receipts) < TODAY


def test_demo_and_own_data_are_never_mixed(demo_client: TestClient) -> None:
    own_receipts = demo_client.get("/api/receipts").json()
    demo_receipts = demo_client.get("/demo-api/receipts").json()

    assert len(own_receipts) == 1
    assert len(demo_receipts) > 80
    assert {receipt["store"]["city"] for receipt in demo_receipts} == {
        "VILLAEJEMPLO",
        "PLAYAEJEMPLO",
        # Consum no da la dirección.
        "",
    }


def test_demo_shows_every_analysis(demo_client: TestClient) -> None:
    products = demo_client.get("/demo-api/products").json()
    changes = demo_client.get("/demo-api/analytics/price-changes").json()
    stores = demo_client.get("/demo-api/stores").json()

    assert any(product["variable_weight"] for product in products)
    assert any(product["category_id"] is None for product in products)
    assert changes[0]["percent"] > 0 > changes[-1]["percent"]
    assert all(store["lat"] is not None for store in stores)


def test_own_data_cannot_be_replaced_by_the_demo(demo_client: TestClient) -> None:
    assert demo_client.post("/api/reload").status_code == 404


def test_reloading_discards_the_changes(demo_client: TestClient) -> None:
    before = len(demo_client.get("/demo-api/receipts").json())
    demo_client.delete("/demo-api/data")
    assert demo_client.get("/demo-api/receipts").json() == []

    demo_client.post("/demo-api/reload")
    assert len(demo_client.get("/demo-api/receipts").json()) == before
    assert len(demo_client.get("/api/receipts").json()) == 1


def test_example_pdfs_can_be_imported(demo_client: TestClient) -> None:
    examples = Path(__file__).parents[2] / "frontend" / "public" / "ejemplos"
    files = [("files", (path.name, path.read_bytes())) for path in sorted(examples.glob("*.pdf"))]
    results = demo_client.post("/demo-api/imports", files=files).json()

    assert [result["status"] for result in results] == ["imported"] * 3
