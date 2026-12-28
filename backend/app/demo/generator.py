"""Generación de los tickets inventados de la demo.

Los tickets se crean como texto con el formato de Mercadona y pasan por el mismo
parser que los reales. Las tiendas no existen.
"""

import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.demo.products import DEMO_PRODUCTS, DemoProduct, SaleType

# La misma semilla produce siempre la misma demo para una misma fecha.
SEED = 2026
DAYS_OF_HISTORY = 730
TRAY_WEIGHT_VARIATION = 0.06


@dataclass(frozen=True)
class DemoStore:
    code: str
    address: str
    postal_code: str
    city: str
    # Coordenadas de lugares reales, para que la demo tenga mapa sin buscar nada.
    lat: float
    lon: float
    # Peso al elegir en qué tienda se compra.
    popularity: int


DEMO_STORES = (
    DemoStore("9001", "C/ INVENTADA, 12", "50999", "VILLAEJEMPLO", 41.6488, -0.8891, 60),
    DemoStore("9002", "AVDA. DE LA DEMO, 45", "50999", "VILLAEJEMPLO", 41.6561, -0.9010, 25),
    DemoStore("9003", "PASEO FICTICIO, 3", "50998", "VILLAEJEMPLO", 41.6350, -0.8800, 12),
    DemoStore("9004", "C/ DEL MAR IMAGINARIO, 8", "43999", "PLAYAEJEMPLO", 41.1189, 1.2445, 3),
)


@dataclass(frozen=True)
class DemoLine:
    # Una o dos líneas de texto, tal como se imprimen.
    text: str
    amount_cents: int
    vat_bp: int


def generate_receipts(today: date) -> list[str]:
    """Devuelve los textos de unos dos años de compras, hasta ayer."""
    generator = random.Random(SEED)
    first_day = today - timedelta(days=DAYS_OF_HISTORY)
    price_histories = {
        product.name: _generate_prices(generator, product, first_day) for product in DEMO_PRODUCTS
    }

    receipts: list[str] = []
    day = first_day
    while day < today:
        store = generator.choices(DEMO_STORES, [store.popularity for store in DEMO_STORES])[0]
        lines = [
            generate_line(generator, product, _find_price(price_histories[product.name], day))
            for product in DEMO_PRODUCTS
            if generator.random() < product.frequency
        ]
        moment = datetime(
            day.year, day.month, day.day, generator.randint(10, 20), generator.randint(0, 59)
        )
        number = f"{store.code}-0{generator.randint(10, 25)}-{len(receipts) + 1:06}"
        receipts.append(format_receipt(store, moment, number, lines))
        day += timedelta(days=generator.randint(4, 9))
    return receipts


def _generate_prices(
    generator: random.Random, product: DemoProduct, first_day: date
) -> list[tuple[date, float]]:
    """Reparte el cambio anual en subidas o bajadas sueltas, como en una tienda."""
    price = float(product.price_cents)
    prices = [(first_day, price)]
    day = first_day
    while True:
        days_until_change = generator.randint(90, 210)
        day += timedelta(days=days_until_change)
        if day > first_day + timedelta(days=DAYS_OF_HISTORY):
            return prices
        expected_change = product.yearly_change * days_until_change / 365
        price *= 1 + expected_change * generator.uniform(0.6, 1.4)
        prices.append((day, price))


def _find_price(prices: Sequence[tuple[date, float]], day: date) -> float:
    return next(price for start, price in reversed(prices) if start <= day)


def generate_line(generator: random.Random, product: DemoProduct, price: float) -> DemoLine:
    if product.sale_type is SaleType.WEIGHED:
        price_per_kilo = round(price)
        grams = generator.randint(250, 1400)
        amount = round(price_per_kilo * grams / 1000)
        weight = f"{grams // 1000},{grams % 1000:03}"
        text = (
            f"1 {product.name}\n"
            f"{weight} kg {_format_cents(price_per_kilo)} €/kg {_format_cents(amount)}"
        )
        return DemoLine(text, amount, product.vat_bp)

    if product.sale_type is SaleType.TRAY:
        amount = round(price * generator.gauss(1, TRAY_WEIGHT_VARIATION))
        return DemoLine(f"1 {product.name} {_format_cents(amount)}", amount, product.vat_bp)

    # Los precios fijos se redondean a cinco céntimos.
    unit_price = max(5, 5 * round(price / 5))
    quantity = generator.choices([1, 2, 3], [80, 15, 5])[0]
    amount = unit_price * quantity
    printed_unit_price = f" {_format_cents(unit_price)}" if quantity > 1 else ""
    text = f"{quantity} {product.name}{printed_unit_price} {_format_cents(amount)}"
    return DemoLine(text, amount, product.vat_bp)


def format_receipt(
    store: DemoStore, moment: datetime, number: str, lines: Sequence[DemoLine]
) -> str:
    total_by_rate: defaultdict[int, int] = defaultdict(int)
    for line in lines:
        total_by_rate[line.vat_bp] += line.amount_cents

    vat_lines = []
    for rate_bp, total in sorted(total_by_rate.items()):
        base = round(total / (1 + rate_bp / 10_000))
        vat_lines.append(f"{rate_bp // 100}% {_format_cents(base)} {_format_cents(total - base)}")

    return "\n".join(
        [
            "MERCADONA, S.A. A-46103834",
            store.address,
            f"{store.postal_code} {store.city}",
            f"{moment:%d/%m/%Y %H:%M} OP: 1",
            f"FACTURA SIMPLIFICADA: {number}",
            "Descripción P. Unit Importe",
            *(line.text for line in lines),
            f"TOTAL (€) {_format_cents(sum(line.amount_cents for line in lines))}",
            "IVA BASE IMPONIBLE (€) CUOTA (€)",
            *vat_lines,
            "TICKET DE EJEMPLO INVENTADO, SIN VALOR",
        ]
    )


def _format_cents(cents: int) -> str:
    return f"{cents // 100},{cents % 100:02}"
