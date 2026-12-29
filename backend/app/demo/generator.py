"""Generación de los tickets inventados de la demo.

Los tickets se crean como texto, con el formato de cada supermercado, y pasan por
los mismos parsers que los reales. Las tiendas no existen.
"""

import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.demo.products import DEMO_PRODUCTS, DemoProduct, SaleType

# En Consum se compra menos variedad, y sin bandejas de peso variable.
CONSUM_PRODUCTS = tuple(
    product for product in DEMO_PRODUCTS[::2] if product.sale_type is not SaleType.TRAY
)

# La misma semilla produce siempre la misma demo para una misma fecha.
SEED = 2026
DAYS_OF_HISTORY = 730
TRAY_WEIGHT_VARIATION = 0.06
# Consum corta los nombres de producto.
CONSUM_NAME_LENGTH = 19


@dataclass(frozen=True)
class DemoStore:
    code: str
    # Dirección, o nombre corto si el ticket no la trae.
    address: str
    postal_code: str
    city: str
    # Coordenadas de lugares reales, para que la demo tenga mapa sin buscar nada.
    lat: float
    lon: float
    # Peso al elegir en qué tienda se compra.
    popularity: int


MERCADONA_STORES = (
    DemoStore("9001", "C/ INVENTADA, 12", "50999", "VILLAEJEMPLO", 41.6488, -0.8891, 60),
    DemoStore("9002", "AVDA. DE LA DEMO, 45", "50999", "VILLAEJEMPLO", 41.6561, -0.9010, 25),
    DemoStore("9003", "PASEO FICTICIO, 3", "50998", "VILLAEJEMPLO", 41.6350, -0.8800, 12),
    DemoStore("9004", "C/ DEL MAR IMAGINARIO, 8", "43999", "PLAYAEJEMPLO", 41.1189, 1.2445, 3),
)
# El ticket de Consum solo da un nombre corto, así que no hay dirección.
CONSUM_STORES = (DemoStore("0901", "V.Ejemplo", "", "", 41.6440, -0.9080, 30),)
DEMO_STORES = MERCADONA_STORES + CONSUM_STORES


@dataclass(frozen=True)
class DemoLine:
    name: str
    # Gramos si se pesa en caja, y unidades en otro caso.
    quantity: int
    is_weighed: bool
    unit_price_cents: int
    amount_cents: int
    vat_bp: int


def generate_receipts(today: date) -> list[str]:
    """Devuelve los textos de unos dos años de compras, hasta ayer."""
    generator = random.Random(SEED)
    first_day = today - timedelta(days=DAYS_OF_HISTORY)
    # Cada supermercado cambia sus precios por su cuenta.
    price_histories = {
        (is_consum, product.name): _generate_prices(generator, product, first_day)
        for is_consum in (False, True)
        for product in DEMO_PRODUCTS
    }

    receipts: list[str] = []
    day = first_day
    while day < today:
        store = generator.choices(DEMO_STORES, [store.popularity for store in DEMO_STORES])[0]
        is_consum = store in CONSUM_STORES
        lines = [
            generate_line(
                generator, product, _find_price(price_histories[is_consum, product.name], day)
            )
            for product in (CONSUM_PRODUCTS if is_consum else DEMO_PRODUCTS)
            if generator.random() < product.frequency
        ]
        moment = datetime(
            day.year, day.month, day.day, generator.randint(10, 20), generator.randint(0, 59)
        )
        format_receipt = format_consum_receipt if is_consum else format_mercadona_receipt
        receipts.append(format_receipt(store, moment, len(receipts) + 1, lines))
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
        return DemoLine(product.name, grams, True, price_per_kilo, amount, product.vat_bp)

    if product.sale_type is SaleType.TRAY:
        amount = round(price * generator.gauss(1, TRAY_WEIGHT_VARIATION))
        return DemoLine(product.name, 1, False, amount, amount, product.vat_bp)

    # Los precios fijos se redondean a cinco céntimos.
    unit_price = max(5, 5 * round(price / 5))
    quantity = generator.choices([1, 2, 3], [80, 15, 5])[0]
    return DemoLine(
        product.name, quantity, False, unit_price, unit_price * quantity, product.vat_bp
    )


def format_mercadona_receipt(
    store: DemoStore, moment: datetime, number: int, lines: Sequence[DemoLine]
) -> str:
    vat_lines = [
        f"{rate_bp // 100}% {_format_cents(base)} {_format_cents(tax)}"
        for rate_bp, base, tax in _sum_vat(lines)
    ]
    return "\n".join(
        [
            "MERCADONA, S.A. A-46103834",
            store.address,
            f"{store.postal_code} {store.city}",
            f"{moment:%d/%m/%Y %H:%M} OP: 1",
            f"FACTURA SIMPLIFICADA: {store.code}-010-{number:06}",
            "Descripción P. Unit Importe",
            *(_format_mercadona_line(line) for line in lines),
            f"TOTAL (€) {_format_cents(sum(line.amount_cents for line in lines))}",
            "IVA BASE IMPONIBLE (€) CUOTA (€)",
            *vat_lines,
            "TICKET DE EJEMPLO INVENTADO, SIN VALOR",
        ]
    )


def _format_mercadona_line(line: DemoLine) -> str:
    amount = _format_cents(line.amount_cents)
    unit_price = _format_cents(line.unit_price_cents)
    if line.is_weighed:
        return f"1 {line.name}\n{_format_kilos(line.quantity)} kg {unit_price} €/kg {amount}"
    return f"{line.quantity} {line.name}{_format_unit_price(line)} {amount}"


def format_consum_receipt(
    store: DemoStore, moment: datetime, number: int, lines: Sequence[DemoLine]
) -> str:
    vat_lines = [
        " ".join(_format_cents(value) for value in (base, rate_bp, tax, base + tax))
        for rate_bp, base, tax in _sum_vat(lines)
    ]
    return "\n".join(
        [
            f"{int(store.code)} - {store.address}",
            f"C:{store.code} 01 {moment:%d.%m.%Y %H:%M} {number:06}",
            "CANT ARTICULO PVP EUROS",
            *(_format_consum_line(line) for line in lines),
            f"Total factura: {_format_cents(sum(line.amount_cents for line in lines))}",
            "Base IVA Cuota Importe",
            *vat_lines,
            "CONSUM, S.COOP.V. F46078986",
            "TICKET DE EJEMPLO INVENTADO, SIN VALOR",
        ]
    )


def _format_consum_line(line: DemoLine) -> str:
    quantity = _format_kilos(line.quantity) if line.is_weighed else str(line.quantity)
    name = line.name[:CONSUM_NAME_LENGTH].strip()
    return f"{quantity} {name}{_format_unit_price(line)} {_format_cents(line.amount_cents)}"


def _format_unit_price(line: DemoLine) -> str:
    """El precio unitario solo se imprime si hay varias unidades."""
    has_several = not line.is_weighed and line.quantity > 1
    return f" {_format_cents(line.unit_price_cents)}" if has_several else ""


def _sum_vat(lines: Sequence[DemoLine]) -> list[tuple[int, int, int]]:
    """Devuelve el tipo, la base y la cuota de cada tipo de IVA."""
    total_by_rate: defaultdict[int, int] = defaultdict(int)
    for line in lines:
        total_by_rate[line.vat_bp] += line.amount_cents
    result = []
    for rate_bp, total in sorted(total_by_rate.items()):
        base = round(total / (1 + rate_bp / 10_000))
        result.append((rate_bp, base, total - base))
    return result


def _format_kilos(grams: int) -> str:
    return f"{grams // 1000},{grams % 1000:03}"


def _format_cents(cents: int) -> str:
    return f"{cents // 100},{cents % 100:02}"
