"""Parser de los tickets digitales de Mercadona.

El ticket tiene cuatro partes: cabecera, tabla de productos, desglose de IVA y
datos de pago. Los datos de pago ni se leen ni se conservan.
"""

import re
from dataclasses import dataclass
from datetime import datetime

from app.parsers.base import (
    ParsedLine,
    ParsedReceipt,
    ParsedStore,
    ParsedVat,
    ReceiptFormatError,
    ReceiptKind,
    Unit,
    UnitPriceSource,
)
from app.parsers.numbers import divide_rounding, parse_basis_points, parse_cents, parse_milli

COMPANY_ID = "A-46103834"
AMOUNT = r"-?\d{1,3}(?:\.\d{3})*,\d{2}"

# «46999 VILLAEJEMPLO»
POSTAL_CODE_LINE = re.compile(r"^(?P<postal_code>\d{5}) (?P<city>.+)$")
# «27/02/2026 15:44 OP: 1234567». El número de operación no se conserva.
DATE_LINE = re.compile(r"^(?P<date>\d{2}/\d{2}/\d{4} \d{2}:\d{2})\b")
# «FACTURA SIMPLIFICADA: 9999-020-954444»
PURCHASE_NUMBER_LINE = re.compile(r"^FACTURA SIMPLIFICADA: (?P<number>\d{4}-\d{3}-\d+)$")
# «DEVOLUCIÓN: 9999-023-173640»
REFUND_NUMBER_LINE = re.compile(r"^DEVOLUCIÓN: (?P<number>\d{4}-\d{3}-\d+)$")
# «FRA. SIMPLIF. ORIGEN: 9998-012-908639»
REFUND_ORIGIN_LINE = re.compile(r"^FRA\. SIMPLIF\. ORIGEN: (?P<number>\d{4}-\d{3}-\d+)$")

# «Descripción P. Unit Importe» o, desde finales de 2026, «Cnt. Descripción P. Unit Importe»
TABLE_HEADER_LINE = re.compile(r"^(?:Cnt\. )?Descripción P\. Unit Importe$")
# «TOTAL (€) 27,00»
TOTAL_LINE = re.compile(rf"^TOTAL \(€\) (?P<total>{AMOUNT})$")
# «1 NUEZ NATURAL 2,60» o «2 TORTITA CAMPESTRE 1,75 3,50»
PRODUCT_LINE = re.compile(rf"^(?P<quantity>-?\d+) (?P<name>.+?) (?P<amount>{AMOUNT})$")
# «TORTITA CAMPESTRE 1,75»: lo que queda cuando el precio unitario está impreso
NAME_WITH_UNIT_PRICE = re.compile(rf"^(?P<name>.+) (?P<unit_price>{AMOUNT})$")
# «1 TOMATE ROSA», primera línea de un producto pesado en caja
WEIGHED_NAME_LINE = re.compile(r"^(?P<count>-?\d+) (?P<name>.+)$")
# «0,308 kg 2,49 €/kg 0,77», segunda línea de un producto pesado en caja
WEIGHT_LINE = re.compile(
    rf"^(?P<weight>\d+,\d{{1,3}}) kg (?P<price>{AMOUNT}) €/kg (?P<amount>{AMOUNT})$"
)
# «4% 4,52 0,18» o, en el formato nuevo, «4% 4,52 0,18 4,70»
VAT_LINE = re.compile(
    rf"^(?P<rate>\d+(?:,\d+)?)% (?P<base>{AMOUNT}) (?P<tax>{AMOUNT})(?: {AMOUNT})?$"
)

# Sustituye en el texto saneado a cualquier línea desconocida de la tabla.
UNRECOGNIZED_PLACEHOLDER = "[línea no reconocida]"


@dataclass(frozen=True)
class _Sections:
    """El ticket dividido por sus dos referencias fijas: cabecera de la tabla y total."""

    header: list[str]
    table_header: str
    products: list[str]
    total: str
    after_total: list[str]


@dataclass(frozen=True)
class _ProductTable:
    lines: list[ParsedLine]
    unrecognized: list[str]
    sanitized: list[str]


class MercadonaParser:
    name = "mercadona"
    version = "1"

    def matches(self, text: str) -> bool:
        return COMPANY_ID in text and "Descripción" in text

    def parse(self, text: str) -> ParsedReceipt:
        sections = _split_sections(text)
        kind, receipt_number, refund_of_number = _read_numbers(sections.header)
        store = _read_store(sections.header, store_code=receipt_number.split("-")[0])
        purchased_at = _read_date(sections.header)
        table = _read_products(sections.products)
        total_match = _find_first(TOTAL_LINE, [sections.total], "el total")
        vat_lines = [line for line in sections.after_total if VAT_LINE.match(line)]

        return ParsedReceipt(
            kind=kind,
            store=store,
            receipt_number=receipt_number,
            refund_of_number=refund_of_number,
            purchased_at=purchased_at,
            total_cents=parse_cents(total_match["total"]),
            lines=tuple(table.lines),
            vat=tuple(_read_vat(line) for line in vat_lines),
            unrecognized_lines=tuple(table.unrecognized),
            sanitized_text=_build_sanitized_text(sections, store, table, vat_lines),
        )


def _split_sections(text: str) -> _Sections:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    lines = [line for line in lines if line]

    table_start = _find_index(TABLE_HEADER_LINE, lines, "la tabla de productos")
    table_end = _find_index(TOTAL_LINE, lines, "el total")
    if table_end < table_start:
        raise ReceiptFormatError("El total aparece antes que los productos")

    return _Sections(
        header=lines[:table_start],
        table_header=lines[table_start],
        products=lines[table_start + 1 : table_end],
        total=lines[table_end],
        after_total=lines[table_end + 1 :],
    )


def _find_index(pattern: re.Pattern[str], lines: list[str], what: str) -> int:
    for index, line in enumerate(lines):
        if pattern.match(line):
            return index
    raise ReceiptFormatError(f"No se encuentra {what}")


def _find_first(pattern: re.Pattern[str], lines: list[str], what: str) -> re.Match[str]:
    for line in lines:
        match = pattern.match(line)
        if match:
            return match
    raise ReceiptFormatError(f"No se encuentra {what}")


def _read_numbers(header: list[str]) -> tuple[ReceiptKind, str, str | None]:
    is_refund = any(REFUND_NUMBER_LINE.match(line) for line in header)
    if not is_refund:
        purchase = _find_first(PURCHASE_NUMBER_LINE, header, "el número de factura")
        return ReceiptKind.PURCHASE, purchase["number"], None

    refund = _find_first(REFUND_NUMBER_LINE, header, "el número de devolución")
    origin = _find_first(REFUND_ORIGIN_LINE, header, "la factura de origen")
    return ReceiptKind.REFUND, refund["number"], origin["number"]


def _read_store(header: list[str], store_code: str) -> ParsedStore:
    postal_index = _find_index(POSTAL_CODE_LINE, header, "el código postal")
    postal_match = _find_first(POSTAL_CODE_LINE, header, "el código postal")
    if postal_index == 0 or COMPANY_ID in header[postal_index - 1]:
        raise ReceiptFormatError("No se encuentra la dirección de la tienda")

    return ParsedStore(
        chain=MercadonaParser.name,
        store_code=store_code,
        # La calle ocupa siempre la línea anterior al código postal.
        address=header[postal_index - 1],
        postal_code=postal_match["postal_code"],
        city=postal_match["city"],
    )


def _read_date(header: list[str]) -> datetime:
    match = _find_first(DATE_LINE, header, "la fecha")
    try:
        return datetime.strptime(match["date"], "%d/%m/%Y %H:%M")
    except ValueError as error:
        raise ReceiptFormatError("La fecha no es válida") from error


def _read_products(table: list[str]) -> _ProductTable:
    result = _ProductTable(lines=[], unrecognized=[], sanitized=[])
    # Un producto pesado ocupa dos líneas: se guarda el nombre hasta leer el peso.
    pending_name_line: str | None = None

    for line in table:
        weight_match = WEIGHT_LINE.match(line)
        if weight_match and pending_name_line is not None:
            result.lines.append(_read_weighed_product(pending_name_line, weight_match))
            result.sanitized.extend([pending_name_line, line])
            pending_name_line = None
            continue

        if pending_name_line is not None:
            _add_unrecognized(result, pending_name_line)
            pending_name_line = None

        product_match = PRODUCT_LINE.match(line)
        if product_match and int(product_match["quantity"]) != 0:
            result.lines.append(_read_unit_product(product_match))
            result.sanitized.append(line)
        elif WEIGHED_NAME_LINE.match(line) and not weight_match:
            pending_name_line = line
        else:
            _add_unrecognized(result, line)

    if pending_name_line is not None:
        _add_unrecognized(result, pending_name_line)
    return result


def _add_unrecognized(result: _ProductTable, line: str) -> None:
    result.unrecognized.append(line)
    result.sanitized.append(UNRECOGNIZED_PLACEHOLDER)


def _read_weighed_product(name_line: str, weight_match: re.Match[str]) -> ParsedLine:
    name_match = _find_first(WEIGHED_NAME_LINE, [name_line], "el nombre del producto")
    amount_cents = parse_cents(weight_match["amount"])
    weight_milli = parse_milli(weight_match["weight"])
    return ParsedLine(
        raw_name=name_match["name"],
        # En una devolución el importe es negativo, y el peso lo acompaña.
        quantity_milli=-weight_milli if amount_cents < 0 else weight_milli,
        unit=Unit.KILOGRAM,
        unit_price_cents=parse_cents(weight_match["price"]),
        unit_price_source=UnitPriceSource.PRINTED,
        amount_cents=amount_cents,
    )


def _read_unit_product(match: re.Match[str]) -> ParsedLine:
    quantity = int(match["quantity"])
    amount_cents = parse_cents(match["amount"])
    name = match["name"]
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


def _read_vat(line: str) -> ParsedVat:
    match = _find_first(VAT_LINE, [line], "el IVA")
    return ParsedVat(
        rate_bp=parse_basis_points(match["rate"]),
        base_cents=parse_cents(match["base"]),
        tax_cents=parse_cents(match["tax"]),
    )


def _build_sanitized_text(
    sections: _Sections, store: ParsedStore, table: _ProductTable, vat_lines: list[str]
) -> str:
    """Reconstruye el ticket solo con lo permitido; lo demás se descarta."""
    header = [f"MERCADONA, S.A. {COMPANY_ID}", store.address, f"{store.postal_code} {store.city}"]
    for line in sections.header:
        date_match = DATE_LINE.match(line)
        if date_match:
            header.append(date_match["date"])
        elif (
            PURCHASE_NUMBER_LINE.match(line)
            or REFUND_NUMBER_LINE.match(line)
            or REFUND_ORIGIN_LINE.match(line)
        ):
            header.append(line)

    body = [sections.table_header, *table.sanitized, sections.total, *vat_lines]
    return "\n".join(header + body)
