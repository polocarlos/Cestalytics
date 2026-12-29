from datetime import datetime

import pytest

from app.parsers.base import ReceiptFormatError, ReceiptKind, Unit, UnitPriceSource
from app.parsers.consum import ConsumParser
from app.parsers.registry import SUPERMARKETS, find_parser
from tests.sample_receipts import CLASSIC_RECEIPT, CONSUM_RECEIPT

parser = ConsumParser()


def test_each_receipt_has_only_one_parser() -> None:
    for text, expected in ((CLASSIC_RECEIPT, "mercadona"), (CONSUM_RECEIPT, "consum")):
        assert [market.key for market in SUPERMARKETS if market.parser.matches(text)] == [expected]
    assert find_parser("Una carta cualquiera") is None


def test_receipt_balances_without_the_donation() -> None:
    receipt = parser.parse(CONSUM_RECEIPT)

    assert receipt.total_cents == 560
    assert receipt.unrecognized_lines == ()
    assert receipt.lines_match_total
    assert receipt.vat_matches_total


def test_reads_the_header() -> None:
    receipt = parser.parse(CONSUM_RECEIPT)

    assert receipt.kind is ReceiptKind.PURCHASE
    assert receipt.receipt_number == "0901-07-654321"
    assert receipt.purchased_at == datetime(2026, 10, 3, 14, 23)
    assert (receipt.store.store_code, receipt.store.name) == ("0901", "V.Ejemplo")
    assert receipt.store.address == ""


def test_cashier_code_does_not_identify_the_receipt() -> None:
    next_receipt = CONSUM_RECEIPT.replace(" 654321", " 654322")

    numbers = {parser.parse(text).receipt_number for text in (CONSUM_RECEIPT, next_receipt)}
    assert len(numbers) == 2


def test_reads_units_voided_and_weighed_products() -> None:
    bread, pizza, voided, mortadella, _ = parser.parse(CONSUM_RECEIPT).lines

    assert (bread.raw_name, bread.unit_price_cents) == ("PAN INVENTADO 250GR", 120)
    assert (pizza.raw_name, pizza.quantity_milli) == ("PIZZA IMAGINARIA", 2000)
    assert pizza.unit_price_source is UnitPriceSource.PRINTED
    assert (voided.quantity_milli, voided.amount_cents) == (-1000, -175)
    # El ticket solo da el peso y el importe: el precio por kilo se calcula.
    assert (mortadella.unit, mortadella.quantity_milli) == (Unit.KILOGRAM, 200)
    assert mortadella.unit_price_cents == 1250
    assert mortadella.unit_price_source is UnitPriceSource.COMPUTED


def test_unknown_line_is_reported() -> None:
    text = CONSUM_RECEIPT.replace("Acumula al cheque 0,18", "CUPÓN MISTERIOSO")
    receipt = parser.parse(text)

    assert receipt.unrecognized_lines == ("CUPÓN MISTERIOSO",)
    assert "MISTERIOSO" not in receipt.sanitized_text


def test_sanitized_text_can_be_parsed_again() -> None:
    receipt = parser.parse(CONSUM_RECEIPT)

    assert parser.matches(receipt.sanitized_text)
    assert parser.parse(receipt.sanitized_text) == receipt


def test_sanitized_text_has_no_personal_data() -> None:
    text = CONSUM_RECEIPT.replace("DNI Socio-Cliente: 00000000T", "Socio-Cliente 0000000000001")
    for receipt_text in (CONSUM_RECEIPT, text):
        sanitized = parser.parse(receipt_text).sanitized_text
        for forbidden in ("Socio", "00000000", "****", "Tlf", "PERSONA", "000123", "DONACIÓN"):
            assert forbidden not in sanitized


@pytest.mark.parametrize(
    "removed_line",
    ["901 - V.Ejemplo", "C:0901 07/000123 03.10.2026 14:23 654321", "Total factura: 5,60"],
)
def test_missing_essential_data_is_an_error(removed_line: str) -> None:
    with pytest.raises(ReceiptFormatError):
        parser.parse(CONSUM_RECEIPT.replace(removed_line + "\n", ""))
