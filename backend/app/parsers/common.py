"""Piezas que comparten los parsers de los distintos supermercados."""

import re
from dataclasses import dataclass, field

from app.parsers.base import ParsedLine, ReceiptFormatError, Unit, UnitPriceSource
from app.parsers.numbers import divide_rounding, parse_cents

# «27,00» o «1.234,50»
AMOUNT = r"-?\d{1,3}(?:\.\d{3})*,\d{2}"
# «TORTITA CAMPESTRE 1,75»: lo que queda cuando el precio unitario está impreso
NAME_WITH_UNIT_PRICE = re.compile(rf"^(?P<name>.+) (?P<unit_price>{AMOUNT})$")

# Sustituye en el texto saneado a cualquier línea desconocida de la tabla.
UNRECOGNIZED_PLACEHOLDER = "[línea no reconocida]"


@dataclass(frozen=True)
class ProductTable:
    lines: list[ParsedLine] = field(default_factory=list)
    unrecognized: list[str] = field(default_factory=list)
    # Las mismas líneas, sin nada que no se haya reconocido.
    sanitized: list[str] = field(default_factory=list)

    def add(self, product: ParsedLine, *source_lines: str) -> None:
        self.lines.append(product)
        self.sanitized.extend(source_lines)

    def add_unrecognized(self, line: str) -> None:
        self.unrecognized.append(line)
        self.sanitized.append(UNRECOGNIZED_PLACEHOLDER)


def clean_lines(text: str) -> list[str]:
    """Quita los espacios repetidos y las líneas vacías."""
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return [line for line in lines if line]


def find_index(pattern: re.Pattern[str], lines: list[str], what: str) -> int:
    for index, line in enumerate(lines):
        if pattern.match(line):
            return index
    raise ReceiptFormatError(f"No se encuentra {what}")


def find_first(pattern: re.Pattern[str], lines: list[str], what: str) -> re.Match[str]:
    for line in lines:
        match = pattern.match(line)
        if match:
            return match
    raise ReceiptFormatError(f"No se encuentra {what}")


def read_unit_product(quantity: int, name: str, amount_cents: int) -> ParsedLine:
    """Lee un producto vendido por unidades, con el precio unitario impreso o sin él."""
    unit_price_cents = divide_rounding(abs(amount_cents), abs(quantity))
    unit_price_source = UnitPriceSource.COMPUTED

    # El precio unitario solo se imprime si hay varias unidades. Se comprueba que
    # la multiplicación cuadre para no confundirlo con un número del nombre.
    price_match = NAME_WITH_UNIT_PRICE.match(name)
    if price_match:
        printed_price = parse_cents(price_match["unit_price"])
        if abs(printed_price * quantity) == abs(amount_cents):
            name = price_match["name"]
            unit_price_cents = abs(printed_price)
            unit_price_source = UnitPriceSource.PRINTED

    return ParsedLine(
        raw_name=name,
        quantity_milli=quantity * 1000,
        unit=Unit.UNIT,
        unit_price_cents=unit_price_cents,
        unit_price_source=unit_price_source,
        amount_cents=amount_cents,
    )
