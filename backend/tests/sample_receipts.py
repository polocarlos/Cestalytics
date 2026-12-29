"""Tickets inventados que reproducen las variantes del formato de Mercadona.

Las tiendas, los productos, los precios y los números no son reales.
"""

import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

CLASSIC_RECEIPT = """\
MERCADONA, S.A. A-46103834
C/ INVENTADA, 12
46999 VILLAEJEMPLO
TELÉFONO: 960000000
27/02/2026 15:44 OP: 1234567
FACTURA SIMPLIFICADA: 9999-020-100001
Descripción P. Unit Importe
1 PAN DE PRUEBA 1,20
2 TORTITA IMAGINARIA 1,75 3,50
1 BOLSA PLASTICO 0,15
1 TOMATE FICTICIO
0,308 kg 2,50 €/kg 0,77
TOTAL (€) 5,62
TARJETA BANCARIA 5,62
IVA BASE IMPONIBLE (€) CUOTA (€)
4% 1,89 0,08
10% 3,18 0,32
21% 0,12 0,03
TOTAL 5,19 0,43
TARJ BANCARIA: **** **** **** 0000
N.C: 000000001 AUT: 000002
AID: A0000000000000 ARC: 00
Importe: 5,62 € DEBIT MASTERCARD
SE ADMITEN DEVOLUCIONES CON TICKET
"""

# Formato de finales de 2026: columna «Cnt.», total por tipo de IVA y sin teléfono.
NEW_LAYOUT_RECEIPT = """\
MERCADONA, S.A. A-46103834
AV INVENTADA, 12
46999 VILLAEJEMPLO
03/12/2026 11:26 OP: 123456
FACTURA SIMPLIFICADA: 9999-011-200001
Cnt. Descripción P. Unit Importe
2 PAÑUELOS 4 CAP 10X10 1,10 2,20
1 BOMBON DE MENTIRA 3,50
TOTAL (€) 5,70
TARJETA BANCARIA 5,70
IVA BASE IMP. (€) CUOTA (€) TOTAL (€)
10% 3,18 0,32 3,50
21% 1,82 0,38 2,20
TOTAL 5,00 0,70 5,70
TARJ. BANCARIA: **** **** **** 0000
AUT: 000002 ARC: 00 AID: A0000000000000
SE ADMITEN DEVOLUCIONES CON TICKET
"""

# Tipos rebajados de finales de 2024, incluido uno con decimales.
REDUCED_VAT_RECEIPT = """\
MERCADONA, S.A. A-46103834
C/ SUPUESTA 3
46998 VILLASUPUESTA
TELÉFONO: 960000001
10/10/2024 20:00 OP: 1234
FACTURA SIMPLIFICADA: 9998-012-300001
Descripción P. Unit Importe
1 LECHE SUPUESTA 1,02
1 PASTA SUPUESTA 2,15
TOTAL (€) 3,17
IVA BASE IMPONIBLE (€) CUOTA (€)
2% 1,00 0,02
7,5% 2,00 0,15
TOTAL 3,00 0,17
"""

REFUND_RECEIPT = """\
MERCADONA, S.A. A-46103834
***** DEVOLUCIÓN *****
C/ INVENTADA, 12
46999 VILLAEJEMPLO
TELÉFONO: 960000000
28/02/2026 20:42 OP: 1234568
DEVOLUCIÓN: 9999-023-400001
FRA. SIMPLIF. ORIGEN: 9999-020-100001
Descripción P. Unit Importe
-2 TORTITA IMAGINARIA 1,75 -3,50
TOTAL (€) -3,50
TARJETA BANCARIA -3,50
IVA BASE IMPONIBLE (€) CUOTA (€)
10% -3,18 -0,32
TOTAL -3,18 -0,32
TARJ BANCARIA: **** **** **** 0000
Importe: -3,50 €
"""


# Consum: sin dirección, con un producto anulado, uno al peso, puntos del programa
# de socios y una donación, que se cobra aparte del total.
CONSUM_RECEIPT = """\
901 - V.Ejemplo
Tlf.960000002
C:0901 07/000123 03.10.2026 14:23 654321
TOTAL
CANT ARTICULO PVP EUROS
----------------------------------------
1 PAN INVENTADO 250GR 1,20
2 PIZZA IMAGINARIA 1,75 3,50
-1 PIZZA IMAGINARIA -1,75
Acumula al cheque 0,18
0,200 MORTADELA FICTICIA 2,50
1 BOLSA COMPRA RECICL 0,15
DNI Socio-Cliente: 00000000T
----------------------------------------
Total factura: 5,60
IMPORTE A ABONAR 6,60
Tarj. Crédito 6,60
Cambio 0,00
Cobros por cuenta ajena
1 DONACIÓN IMAGINARIA 1,00
Total cobros por cuenta ajena: 1,00
-------Venta Tarjeta Bancaria-------
AJENAS BANCO C:0901 Tarjeta:************0000
IMPORTE: 6,60 € Autori:000001 00/A0000000000000
FACTURA SIMPLIFICADA
Base IVA Cuota Importe
3,86 10,00 0,39 4,25
1,15 4,00 0,05 1,20
0,12 21,00 0,03 0,15
CONSUM, S.COOP.V.
N.I.F.F46078986
Te ha atendido: PERSONA INVENTADA
"""


def make_pdf(text: str, comment: str = "") -> bytes:
    """Crea un PDF con el texto dado. El comentario cambia el fichero, no el ticket."""
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=A4)
    canvas.setSubject(comment)
    text_object = canvas.beginText(60, 780)
    text_object.setFont("Helvetica", 10)
    text_object.textLines(text)
    canvas.drawText(text_object)
    canvas.save()
    return buffer.getvalue()


def make_scanned_pdf() -> bytes:
    """Crea un PDF con dibujos y sin texto, como el que produce un escáner."""
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=A4)
    canvas.rect(60, 400, 200, 300, fill=1)
    canvas.save()
    return buffer.getvalue()


def make_simple_receipt(
    day: int, products: list[tuple[str, int]], vat_lines: list[str] | None = None
) -> str:
    """Crea un ticket de enero de 2026 con los productos y precios indicados, en céntimos.

    Sin desglose de IVA explícito, todo lleva el 0 %, que evita los redondeos.
    """
    total = format_cents(sum(price for _, price in products))
    lines = [f"1 {name} {format_cents(price)}" for name, price in products]
    return "\n".join(
        [
            "MERCADONA, S.A. A-46103834",
            "C/ INVENTADA, 12",
            "46999 VILLAEJEMPLO",
            f"{day:02}/01/2026 12:00 OP: 1",
            f"FACTURA SIMPLIFICADA: 9999-030-{day:06}",
            "Descripción P. Unit Importe",
            *lines,
            f"TOTAL (€) {total}",
            "IVA BASE IMPONIBLE (€) CUOTA (€)",
            *(vat_lines or [f"0% {total} 0,00"]),
        ]
    )


def format_cents(cents: int) -> str:
    return f"{cents // 100},{cents % 100:02}"
