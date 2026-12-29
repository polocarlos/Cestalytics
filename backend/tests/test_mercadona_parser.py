from datetime import datetime

import pytest

from app.parsers.base import ReceiptFormatError, ReceiptKind, Unit, UnitPriceSource
from app.parsers.common import UNRECOGNIZED_PLACEHOLDER
from app.parsers.mercadona import MercadonaParser
from tests.sample_receipts import (
    CLASSIC_RECEIPT,
    NEW_LAYOUT_RECEIPT,
    REDUCED_VAT_RECEIPT,
    REFUND_RECEIPT,
)

ALL_RECEIPTS = [CLASSIC_RECEIPT, NEW_LAYOUT_RECEIPT, REDUCED_VAT_RECEIPT, REFUND_RECEIPT]
parser = MercadonaParser()


@pytest.mark.parametrize("text", ALL_RECEIPTS)
def test_every_layout_is_recognized_and_balances(text: str) -> None:
    receipt = parser.parse(text)

    assert parser.matches(text)
    assert receipt.unrecognized_lines == ()
    assert receipt.lines_match_total
    assert receipt.vat_matches_total


def test_reads_the_header() -> None:
    receipt = parser.parse(CLASSIC_RECEIPT)

    assert receipt.kind is ReceiptKind.PURCHASE
    assert receipt.receipt_number == "9999-020-100001"
    assert receipt.purchased_at == datetime(2026, 2, 27, 15, 44)
    assert receipt.total_cents == 562
    assert receipt.store.store_code == "9999"
    assert receipt.store.address == "C/ INVENTADA, 12"
    assert receipt.store.postal_code == "46999"
    assert receipt.store.city == "VILLAEJEMPLO"


def test_single_unit_price_is_the_amount() -> None:
    line = parser.parse(CLASSIC_RECEIPT).lines[0]

    assert line.raw_name == "PAN DE PRUEBA"
    assert line.quantity_milli == 1000
    assert line.unit_price_cents == 120
    assert line.unit_price_source is UnitPriceSource.COMPUTED


def test_several_units_use_the_printed_price() -> None:
    line = parser.parse(CLASSIC_RECEIPT).lines[1]

    assert line.raw_name == "TORTITA IMAGINARIA"
    assert line.quantity_milli == 2000
    assert line.unit_price_cents == 175
    assert line.unit_price_source is UnitPriceSource.PRINTED
    assert line.amount_cents == 350


def test_weighed_product_joins_its_two_lines() -> None:
    line = parser.parse(CLASSIC_RECEIPT).lines[3]

    assert line.raw_name == "TOMATE FICTICIO"
    assert line.unit is Unit.KILOGRAM
    assert line.quantity_milli == 308
    assert line.unit_price_cents == 250
    assert line.amount_cents == 77


def test_number_inside_the_name_is_not_a_price() -> None:
    text = CLASSIC_RECEIPT.replace("1 PAN DE PRUEBA 1,20", "1 REFRESCO 0,33 1,20")
    line = parser.parse(text).lines[0]

    assert line.raw_name == "REFRESCO 0,33"
    assert line.unit_price_cents == 120


def test_reads_decimal_vat_rates() -> None:
    receipt = parser.parse(REDUCED_VAT_RECEIPT)

    assert [vat.rate_bp for vat in receipt.vat] == [200, 750]


def test_refund_points_to_the_original_receipt() -> None:
    receipt = parser.parse(REFUND_RECEIPT)

    assert receipt.kind is ReceiptKind.REFUND
    assert receipt.refund_of_number == "9999-020-100001"
    assert receipt.total_cents == -350
    assert receipt.lines[0].quantity_milli == -2000
    assert receipt.lines[0].unit_price_cents == 175


@pytest.mark.parametrize("unknown_line", ["*** AVISO RARO ***", "1 PRODUCTO SIN IMPORTE"])
def test_unknown_product_line_is_reported(unknown_line: str) -> None:
    text = CLASSIC_RECEIPT.replace("1 BOLSA PLASTICO 0,15", unknown_line)
    receipt = parser.parse(text)

    assert receipt.unrecognized_lines == (unknown_line,)
    assert not receipt.lines_match_total
    assert unknown_line not in receipt.sanitized_text
    assert UNRECOGNIZED_PLACEHOLDER in receipt.sanitized_text


@pytest.mark.parametrize("text", ALL_RECEIPTS)
def test_sanitized_text_can_be_parsed_again(text: str) -> None:
    receipt = parser.parse(text)

    assert parser.parse(receipt.sanitized_text) == receipt


@pytest.mark.parametrize("text", ALL_RECEIPTS)
def test_sanitized_text_has_no_payment_data(text: str) -> None:
    sanitized = parser.parse(text).sanitized_text

    for forbidden in ("****", "TARJ", "AUT:", "AID", "N.C", "OP:", "TELÉFONO"):
        assert forbidden not in sanitized


@pytest.mark.parametrize(
    "removed_line",
    [
        "FACTURA SIMPLIFICADA: 9999-020-100001",
        "27/02/2026 15:44 OP: 1234567",
        "46999 VILLAEJEMPLO",
        "C/ INVENTADA, 12",
        "TOTAL (€) 5,62",
    ],
)
def test_missing_essential_data_is_an_error(removed_line: str) -> None:
    with pytest.raises(ReceiptFormatError):
        parser.parse(CLASSIC_RECEIPT.replace(removed_line + "\n", ""))


def test_impossible_date_is_an_error() -> None:
    with pytest.raises(ReceiptFormatError):
        parser.parse(CLASSIC_RECEIPT.replace("27/02/2026", "31/02/2026"))
