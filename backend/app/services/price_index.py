"""Índice de precios personal: cuánto ha subido lo que se compra a menudo.

El método está explicado en contrato/08-precios.md.
"""

import math
from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass

from app.services.cpi import CpiSeries, load_cpi
from app.services.months import list_months, month_number
from app.services.price_history import PriceHistory, average_by_month

# «Más de 5 compras», en fechas distintas.
MIN_DATES = 6
# Meses que se da por bueno el último precio pagado.
MAX_MONTHS_WITHOUT_PURCHASE = 3
MIN_PRODUCTS = 10
# Parte de la cesta más completa que hace falta para empezar.
START_SHARE = 0.75


@dataclass(frozen=True)
class IndexMonth:
    month: str
    # El primer mes vale 100.
    personal: float
    # Nulo si el INE aún no lo ha publicado.
    official: float | None
    product_count: int


@dataclass(frozen=True)
class IndexProduct:
    product_id: int
    display_name: str
    category_id: int | None
    # Cambio de su precio desde el inicio del índice, en porcentaje.
    percent: float
    # Lo que cambia el índice solo por este producto, en puntos.
    contribution: float


@dataclass(frozen=True)
class PriceIndex:
    months: list[IndexMonth]
    products: list[IndexProduct]
    # Parte del gasto total que cubren esos productos, entre 0 y 1.
    spending_share: float


def calculate_price_index(histories: Collection[PriceHistory]) -> PriceIndex | None:
    """Calcula el índice, o None si no hay productos suficientes."""
    eligible = [history for history in histories if _is_eligible(history)]
    if len(eligible) < MIN_PRODUCTS:
        return None

    monthly_prices = [average_by_month(history) for history in eligible]
    first = min(min(prices) for prices in monthly_prices)
    last = max(price.month for history in histories for price in history.prices)
    months = list_months(first, last)
    available = {
        month: [i for i, prices in enumerate(monthly_prices) if _is_available(prices, month)]
        for month in months
    }
    start = _find_start(months, available)
    if start is None or start == last:
        return None
    months = list_months(start, last)

    # El peso es fijo: lo gastado en cada producto desde que empieza el índice.
    weights = [
        sum(price.amount_cents for price in history.prices if price.month >= start)
        for history in eligible
    ]
    logarithms = [0.0]
    contributions: defaultdict[int, float] = defaultdict(float)
    for previous, month in zip(months, months[1:], strict=False):
        changes = _find_changes(monthly_prices, previous, month)
        total_weight = sum(weights[index] for index in changes)
        step = 0.0
        for index, change in changes.items():
            contribution = weights[index] / total_weight * change if total_weight else 0.0
            contributions[index] += contribution
            step += contribution
        logarithms.append(logarithms[-1] + step)

    official = load_cpi(CpiSeries.FOOD)
    total_cents = sum(price.amount_cents for history in histories for price in history.prices)
    eligible_cents = sum(price.amount_cents for history in eligible for price in history.prices)
    return PriceIndex(
        months=[
            IndexMonth(
                month=month,
                personal=round(100 * math.exp(logarithm), 2),
                official=(
                    round(100 * official[month] / official[start], 2)
                    if month in official and start in official
                    else None
                ),
                product_count=len(available[month]),
            )
            for month, logarithm in zip(months, logarithms, strict=True)
        ],
        products=sorted(
            (
                _describe_product(eligible[index], monthly_prices[index], start, contribution)
                for index, contribution in contributions.items()
            ),
            key=lambda product: product.contribution,
            reverse=True,
        ),
        spending_share=eligible_cents / total_cents,
    )


def _is_eligible(history: PriceHistory) -> bool:
    return history.is_food and not history.is_tray and history.date_count >= MIN_DATES


def _find_last_purchase(prices: dict[str, float], month: str) -> str | None:
    """Último mes con compras hasta el indicado, incluido."""
    return max((purchase for purchase in prices if purchase <= month), default=None)


def _is_available(prices: dict[str, float], month: str) -> bool:
    last_purchase = _find_last_purchase(prices, month)
    if last_purchase is None:
        return False
    return month_number(month) - month_number(last_purchase) <= MAX_MONTHS_WITHOUT_PURCHASE


def _find_start(months: list[str], available: dict[str, list[int]]) -> str | None:
    """Primer mes con una cesta representativa, comparada con la más completa."""
    largest = max(len(products) for products in available.values())
    needed = max(MIN_PRODUCTS, largest * START_SHARE)
    return next((month for month in months if len(available[month]) >= needed), None)


def _find_changes(
    monthly_prices: list[dict[str, float]], previous: str, month: str
) -> dict[int, float]:
    """Cambio de precio de cada producto en un mes, en logaritmos.

    Los logaritmos hacen que una oferta que empieza y acaba deje el índice como
    estaba. Un producto que vuelve tras una pausa larga trae todo lo que cambió
    mientras tanto: si no, esa subida se perdería.
    """
    changes: dict[int, float] = {}
    for index, prices in enumerate(monthly_prices):
        last_purchase = _find_last_purchase(prices, previous)
        if last_purchase is None:
            continue
        if month in prices:
            changes[index] = math.log(prices[month] / prices[last_purchase])
        elif _is_available(prices, month):
            changes[index] = 0.0
    return changes


def _describe_product(
    history: PriceHistory, prices: dict[str, float], start: str, contribution: float
) -> IndexProduct:
    # Si no se había comprado antes del inicio, se parte de su primera compra.
    first_month = _find_last_purchase(prices, start) or min(prices)
    return IndexProduct(
        product_id=history.product_id,
        display_name=history.display_name,
        category_id=history.category_id,
        percent=round(100 * (prices[max(prices)] / prices[first_month] - 1), 1),
        contribution=round(100 * (math.exp(contribution) - 1), 2),
    )
