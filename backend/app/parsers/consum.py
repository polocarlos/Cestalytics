"""Parser de los tickets digitales de Consum.

Se diferencia del de Mercadona en tres cosas: la tienda aparece con un nombre
corto, sin dirección; los nombres de producto se cortan a unos 19 caracteres; y el
ticket incluye el DNI o el número de socio, que ni se lee ni se conserva.
"""

import re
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
from app.parsers.common import (
    AMOUNT,
    ProductTable,
    clean_lines,
    find_first,
    find_index,
    read_unit_product,
)
from app.parsers.numbers import divide_rounding, parse_basis_points, parse_cents, parse_milli

COMPANY_ID = "F46078986"

# «901 - V.Ejemplo»
STORE_LINE = re.compile(r"^\d+ - (?P<name>.+)$")
# «C:0901 07/000123 03.10.2026 14:23 654321»: tienda, caja, empleado, fecha y número.
# El código del empleado identifica a una persona y no se conserva.
NUMBER_LINE = re.compile(
    r"^C:(?P<store>\d{4}) (?P<register>\d{2})(?:/\d+)? "
    r"(?P<date>\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}) (?P<number>\d+)$"
)
TABLE_HEADER_LINE = re.compile(r"^CANT ARTICULO PVP EUROS$")
# «Total factura: 101,25». Las donaciones van después y no forman parte del total.
TOTAL_LINE = re.compile(rf"^Total factura: (?P<total>{AMOUNT})$")
# «1 MANGO 1,33», «2 GYOZA POLLO 4,59 9,18» o «-1 GYOZA POLLO -4,59», que anula uno
PRODUCT_LINE = re.compile(rf"^(?P<quantity>-?\d+) (?P<name>.+?) (?P<amount>{AMOUNT})$")
# «0,195 MORTADELA 1,75»: el peso en kilos y el importe, sin precio por kilo
WEIGHED_LINE = re.compile(rf"^(?P<weight>-?\d+,\d{{3}}) (?P<name>.+) (?P<amount>{AMOUNT})$")
# «32,61 4,00 1,28 33,89»: base, tipo, cuota e importe
VAT_LINE = re.compile(rf"^(?P<base>{AMOUNT}) (?P<rate>\d+,\d{{2}}) (?P<tax>{AMOUNT}) {AMOUNT}$")
# Líneas de la tabla que no son productos. La del socio contiene datos personales.
IGNORED_LINE = re.compile(r"^(?:-+$|Acumula al cheque |(?:DNI )?Socio-Cliente)")


class ConsumParser:
    name = "consum"
    version = "1"

    def matches(self, text: str) -> bool:
        return COMPANY_ID in text and "CANT ARTICULO" in text

    def parse(self, text: str) -> ParsedReceipt:
        lines = clean_lines(text)
        table_start = find_index(TABLE_HEADER_LINE, lines, "la tabla de productos")
        table_end = find_index(TOTAL_LINE, lines, "el total")
        if table_end < table_start:
            raise ReceiptFormatError("El total aparece antes que los productos")

        header = lines[:table_start]
        store_line = find_first(STORE_LINE, header, "la tienda")
        number_line = find_first(NUMBER_LINE, header, "el número de factura")
        table = _read_products(lines[table_start + 1 : table_end])
        total_line = find_first(TOTAL_LINE, lines, "el total")
        total_cents = parse_cents(total_line["total"])
        vat_lines = [line for line in lines[table_end + 1 :] if VAT_LINE.match(line)]

        return ParsedReceipt(
            kind=ReceiptKind.REFUND if total_cents < 0 else ReceiptKind.PURCHASE,
            store=ParsedStore(
                chain=self.name, store_code=number_line["store"], name=store_line["name"]
            ),
            receipt_number="-".join(number_line.group("store", "register", "number")),
            refund_of_number=None,
            purchased_at=_read_date(number_line["date"]),
            total_cents=total_cents,
            lines=tuple(table.lines),
            vat=tuple(_read_vat(line) for line in vat_lines),
            unrecognized_lines=tuple(table.unrecognized),
            # Solo lo permitido: el resto del ticket se descarta.
            sanitized_text="\n".join(
                [
                    f"CONSUM, S.COOP.V. {COMPANY_ID}",
                    store_line[0],
                    "C:{store} {register} {date} {number}".format_map(number_line.groupdict()),
                    lines[table_start],
                    *table.sanitized,
                    total_line[0],
                    *vat_lines,
                ]
            ),
        )


def _read_date(text: str) -> datetime:
    try:
        return datetime.strptime(text, "%d.%m.%Y %H:%M")
    except ValueError as error:
        raise ReceiptFormatError("La fecha no es válida") from error


def _read_products(table: list[str]) -> ProductTable:
    result = ProductTable()
    for line in table:
        if IGNORED_LINE.match(line):
            continue
        weighed = WEIGHED_LINE.match(line)
        product = PRODUCT_LINE.match(line)
        if weighed:
            result.add(_read_weighed_product(weighed), line)
        elif product and int(product["quantity"]) != 0:
            unit_product = read_unit_product(
                quantity=int(product["quantity"]),
                name=product["name"],
                amount_cents=parse_cents(product["amount"]),
            )
            result.add(unit_product, line)
        else:
            result.add_unrecognized(line)
    return result


def _read_weighed_product(match: re.Match[str]) -> ParsedLine:
    weight_milli = parse_milli(match["weight"].removeprefix("-"))
    amount_cents = parse_cents(match["amount"])
    if weight_milli == 0:
        raise ReceiptFormatError("Hay un producto con peso cero")
    return ParsedLine(
        raw_name=match["name"],
        quantity_milli=-weight_milli if amount_cents < 0 else weight_milli,
        unit=Unit.KILOGRAM,
        unit_price_cents=divide_rounding(abs(amount_cents) * 1000, weight_milli),
        unit_price_source=UnitPriceSource.COMPUTED,
        amount_cents=amount_cents,
    )


def _read_vat(line: str) -> ParsedVat:
    match = find_first(VAT_LINE, [line], "el IVA")
    return ParsedVat(
        rate_bp=parse_basis_points(match["rate"]),
        base_cents=parse_cents(match["base"]),
        tax_cents=parse_cents(match["tax"]),
    )
