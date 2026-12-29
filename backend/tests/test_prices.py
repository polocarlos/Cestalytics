import math
from datetime import datetime
from itertools import pairwise

import pytest
from fastapi.testclient import TestClient

from app.parsers.base import Unit
from app.services.cpi import CpiSeries, get_cpi_ratio, load_cpi
from app.services.months import list_months, month_number
from app.services.price_formats import number_formats
from app.services.price_history import PaidPrice, PriceHistory, split_formats
from app.services.price_index import calculate_price_index
from app.services.time_machine import AmountSource, move_sample
from tests.sample_receipts import CLASSIC_RECEIPT, REFUND_RECEIPT, make_pdf, make_simple_receipt


def make_history(
    product_id: int,
    prices: dict[str, int],
    category_key: str = "bread",
    is_tray: bool = False,
    amount_cents: int = 100,
) -> PriceHistory:
    history = PriceHistory(
        product_id, "mercadona", f"Producto {product_id}", 1, category_key, Unit.UNIT, is_tray
    )
    for month, price in prices.items():
        purchased_at = datetime.fromisoformat(f"{month}-10T12:00:00")
        history.prices.append(PaidPrice(purchased_at, price, 1000, amount_cents))
    return history


MONTHS = list_months("2025-01", "2025-07")


def make_steady(count: int, first_id: int = 100) -> list[PriceHistory]:
    return [make_history(first_id + i, dict.fromkeys(MONTHS, 200)) for i in range(count)]


def test_cpi_has_every_month() -> None:
    for series in CpiSeries:
        months = list(load_cpi(series))
        assert all(month_number(b) - month_number(a) == 1 for a, b in pairwise(months))
        assert months[0] == "2023-01"
    # Lo que aún no está publicado usa el último mes disponible.
    assert get_cpi_ratio(CpiSeries.FOOD, max(load_cpi(CpiSeries.FOOD)), "2099-01") == 1


def test_index_needs_enough_products() -> None:
    assert calculate_price_index([]) is None
    assert calculate_price_index(make_steady(9)) is None


def test_index_weighs_each_product_by_its_spending() -> None:
    doubled = make_history(1, dict.fromkeys(MONTHS[:-1], 100) | {MONTHS[-1]: 200}, amount_cents=300)
    index = calculate_price_index([doubled, *make_steady(9)])

    assert index is not None
    assert index.months[0].personal == 100
    # Un producto que se duplica, con una cuarta parte del gasto: 2 elevado a 1/4.
    assert index.months[-1].personal == pytest.approx(100 * 2**0.25, abs=0.01)
    assert (index.products[0].product_id, index.products[0].percent) == (1, 100)
    assert index.spending_share == 1


def test_a_finished_offer_leaves_the_index_as_it_was() -> None:
    offer = make_history(1, {month: 50 if month == "2025-04" else 100 for month in MONTHS})
    index = calculate_price_index([offer, *make_steady(9)])

    assert index is not None
    assert min(month.personal for month in index.months) < 100
    assert index.months[-1].personal == 100


def test_a_product_that_returns_brings_its_whole_change() -> None:
    months = list_months("2025-01", "2025-12")
    prices = dict.fromkeys(["2025-01", "2025-02", "2025-03"], 100)
    returning = make_history(1, prices | dict.fromkeys(["2025-10", "2025-11", "2025-12"], 150))
    steady = [make_history(100 + i, dict.fromkeys(months, 200)) for i in range(10)]
    index = calculate_price_index([returning, *steady])

    assert index is not None
    by_month = {month.month: month for month in index.months}
    # Tras tres meses sin comprarlo deja de contar, y vuelve con la subida entera.
    assert by_month["2025-06"].product_count == 11
    assert by_month["2025-07"].product_count == 10
    assert by_month["2025-09"].personal == 100
    weight = 600 / (600 + 10 * 1200)
    assert by_month["2025-10"].personal == pytest.approx(
        100 * math.exp(weight * math.log(1.5)), 1e-3
    )


@pytest.mark.parametrize(("category_key", "is_tray"), [("alcohol", False), ("meat", True)])
def test_index_leaves_out_alcohol_and_trays(category_key: str, is_tray: bool) -> None:
    rising = {month: 100 + 10 * position for position, month in enumerate(MONTHS)}
    excluded = make_history(1, rising, category_key, is_tray)
    index = calculate_price_index([excluded, *make_steady(10)])

    assert index is not None
    assert index.months[-1].personal == 100
    assert 1 not in {product.product_id for product in index.products}


def test_sample_costs_between_40_and_50_euros() -> None:
    histories = [
        make_history(i, dict.fromkeys(MONTHS, 100 + 37 * i), amount_cents=100 + 37 * i)
        for i in range(30)
    ]
    sample = move_sample(histories, seed=1)

    assert sample is not None
    assert 4000 <= sum(line.amount_cents for line in sample.lines) <= 5000
    assert sample == move_sample(histories, seed=1)
    assert sample != move_sample(histories, seed=2)
    assert move_sample([], seed=1) is None


def test_receipt_uses_the_prices_paid_and_estimates_the_rest(client: TestClient) -> None:
    def make_purchase(date: str, number: int, products: list[tuple[str, int]]) -> str:
        text = make_simple_receipt(1, products)
        return text.replace("01/01/2026", date).replace("9999-030-000001", f"9999-030-{number:06}")

    texts = [
        make_purchase("10/01/2025", 1, [("PAN", 100)]),
        make_purchase("10/01/2026", 2, [("PAN", 120), ("LECHE", 200)]),
    ]
    files = [("files", (f"{i}.pdf", make_pdf(text))) for i, text in enumerate(texts)]
    result = client.post("/api/imports", files=files).json()[1]
    moved = client.get(f"/api/prices/receipts/{result['receipt']['id']}").json()

    assert (moved["base_month"], moved["months"][0], len(moved["months"])) == (
        "2026-01",
        "2025-01",
        13,
    )
    bread, milk = moved["lines"]
    assert bread["amounts"][0] == {"amount_cents": 100, "source": "paid"}
    assert bread["amounts"][-1] == {"amount_cents": 120, "source": "paid"}
    # A más de tres meses de cualquier compra, se corrige con el IPC.
    assert bread["amounts"][6]["source"] == AmountSource.ESTIMATED
    expected = round(200 * get_cpi_ratio(CpiSeries.FOOD, "2026-01", "2025-01"))
    assert milk["amounts"][0] == {"amount_cents": expected, "source": "estimated"}


def test_formats_are_told_apart_by_a_large_jump() -> None:
    # Una lata y un paquete, con sus propias subidas.
    assert number_formats([90, 792, 95, 810]) == {90: 0, 95: 0, 792: 1, 810: 1}
    # Una bajada fuerte pero posible, como la del aceite.
    assert set(number_formats([820, 495]).values()) == {0}
    # Un precio que se duplica poco a poco sigue siendo el mismo formato.
    assert set(number_formats([100, 130, 165, 200]).values()) == {0}
    assert number_formats([]) == {}


def test_catalog_sizes_tell_formats_apart() -> None:
    prices = [190, 200, 115]
    assert set(number_formats(prices).values()) == {0}
    assert number_formats(prices, size_prices=[110, 190]) == {115: 0, 190: 1, 200: 1}
    # Un solo tamaño, o precios que no se parecen, no demuestran nada.
    assert set(number_formats(prices, size_prices=[110]).values()) == {0}
    assert set(number_formats([820, 495], size_prices=[400, 1100]).values()) == {0}


def test_two_sizes_alternate_but_a_price_change_stays() -> None:
    # El mismo salto: dos tamaños que se compran por turnos, o una bajada.
    assert number_formats([99, 165, 99, 165]) == {99: 0, 165: 1}
    assert set(number_formats([165, 165, 99, 99]).values()) == {0}
    # Un salto menor se queda en cambio de precio aunque vaya y venga.
    assert set(number_formats([60, 90, 60, 90]).values()) == {0}


def test_a_can_does_not_make_the_pack_cheaper() -> None:
    pack_and_can = {month: 90 if month == "2025-04" else 800 for month in MONTHS}
    [pack, can] = split_formats(make_history(1, pack_and_can))
    assert (len(pack.prices), len(can.prices)) == (6, 1)

    index = calculate_price_index([pack, can, *make_steady(9)])
    assert index is not None
    assert {month.personal for month in index.months} == {100}


def test_receipt_compares_each_format_with_itself(client: TestClient) -> None:
    prices = [(1, 792), (2, 90), (3, 90), (4, 95)]
    files = [
        ("files", (f"{day}.pdf", make_pdf(make_simple_receipt(day, [("CERVEZA", price)]))))
        for day, price in prices
    ]
    pack_id = client.post("/api/imports", files=files).json()[0]["receipt"]["id"]

    [line] = client.get(f"/api/prices/receipts/{pack_id}").json()["lines"]
    assert {amount["amount_cents"] for amount in line["amounts"]} == {792}
    [product] = client.get("/api/products").json()
    assert [price["format"] for price in product["prices"]] == [1, 0, 0, 0]
    assert not product["variable_weight"]
    # La bajada del 88 % desaparece: solo se comparan las latas.
    [change] = client.get("/api/analytics/price-changes").json()
    assert change["percent"] == pytest.approx(5.6)


def test_refunds_cannot_be_moved(client: TestClient) -> None:
    files = [
        ("files", (f"{i}.pdf", make_pdf(text)))
        for i, text in enumerate([CLASSIC_RECEIPT, REFUND_RECEIPT])
    ]
    refund_id = client.post("/api/imports", files=files).json()[1]["receipt"]["id"]

    assert client.get(f"/api/prices/receipts/{refund_id}").status_code == 409
    assert client.get("/api/prices/receipts/9999").status_code == 404
    assert client.get("/api/prices/index").json() is None
