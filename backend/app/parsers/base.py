"""Piezas comunes a todos los parsers de tickets.

Un parser recibe el texto de un ticket y devuelve datos. No abre ficheros ni
toca la base de datos, y por eso se puede probar solo con texto.

El dinero se expresa en céntimos enteros y las cantidades en milésimas.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class ReceiptKind(StrEnum):
    PURCHASE = "purchase"
    REFUND = "refund"


class Unit(StrEnum):
    UNIT = "unit"
    KILOGRAM = "kg"


class UnitPriceSource(StrEnum):
    PRINTED = "printed"
    COMPUTED = "computed"


@dataclass(frozen=True)
class ParsedStore:
    chain: str
    store_code: str
    # Vacíos si el ticket no trae la dirección.
    address: str = ""
    postal_code: str = ""
    city: str = ""
    # Nombre corto de la tienda, si el ticket lo trae.
    name: str | None = None


@dataclass(frozen=True)
class ParsedLine:
    raw_name: str
    quantity_milli: int
    unit: Unit
    unit_price_cents: int
    unit_price_source: UnitPriceSource
    amount_cents: int


@dataclass(frozen=True)
class ParsedVat:
    # Tipo en centésimas de punto: 7,5 % es 750.
    rate_bp: int
    base_cents: int
    tax_cents: int


@dataclass(frozen=True)
class ParsedReceipt:
    kind: ReceiptKind
    store: ParsedStore
    receipt_number: str
    refund_of_number: str | None
    purchased_at: datetime
    total_cents: int
    lines: tuple[ParsedLine, ...]
    vat: tuple[ParsedVat, ...]
    # Líneas de la tabla de productos que el parser no entiende.
    unrecognized_lines: tuple[str, ...]
    # Texto sin datos de pago, suficiente para volver a leer el ticket.
    sanitized_text: str

    @property
    def lines_match_total(self) -> bool:
        return sum(line.amount_cents for line in self.lines) == self.total_cents

    @property
    def vat_matches_total(self) -> bool:
        return sum(vat.base_cents + vat.tax_cents for vat in self.vat) == self.total_cents


class ReceiptFormatError(Exception):
    """El ticket es de este supermercado, pero su estructura no se reconoce."""


class ReceiptParser(Protocol):
    name: str
    version: str

    def matches(self, text: str) -> bool:
        """Indica si el texto parece un ticket de este supermercado."""
        ...

    def parse(self, text: str) -> ParsedReceipt:
        """Lee el ticket o lanza ReceiptFormatError."""
        ...
