"""Cuánto habría costado una compra en otro mes.

Cada precio sale, por este orden:
  1. De lo que se pagó por ese producto cerca de ese mes.
  2. De una estimación: el precio más cercano, corregido con el IPC.
"""

import random
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import StrEnum

from app.db.models import Receipt
from app.parsers.base import Unit
from app.services.cpi import CpiSeries, get_cpi_ratio
from app.services.months import list_months, month_number
from app.services.price_history import (
    PaidPrice,
    PriceHistory,
    average_by_month,
)

MAX_MONTHS_TO_PURCHASE = 3
SAMPLE_MIN_CENTS = 4000
SAMPLE_MAX_CENTS = 5000
SAMPLE_MIN_DATES = 3


class AmountSource(StrEnum):
    PAID = "paid"
    ESTIMATED = "estimated"


@dataclass(frozen=True)
class MonthAmount:
    amount_cents: int
    source: AmountSource


@dataclass(frozen=True)
class TimeMachineLine:
    product_id: int
    display_name: str
    category_id: int | None
    quantity_milli: int
    unit: Unit
    amount_cents: int
    # Uno por cada mes de la compra.
    amounts: list[MonthAmount]


@dataclass(frozen=True)
class TimeMachine:
    # Mes de los precios originales.
    base_month: str
    months: list[str]
    lines: list[TimeMachineLine]


@dataclass(frozen=True)
class _Item:
    history: PriceHistory
    # Compra real de la que salen la cantidad y el precio.
    price: PaidPrice
    # Importe en el mes de partida.
    base_cents: int


def move_receipt(receipt: Receipt, histories: Collection[PriceHistory]) -> TimeMachine:
    """Calcula lo que habría costado un ticket en cada mes con compras."""
    # El precio de la línea indica también de qué formato es.
    history_by_price = {
        (history.product_id, history.unit, price.price_cents): history
        for history in histories
        for price in history.prices
    }
    items = [
        _Item(
            history_by_price[line.product_id, line.unit, line.unit_price_cents],
            PaidPrice(
                receipt.purchased_at, line.unit_price_cents, line.quantity_milli, line.amount_cents
            ),
            line.amount_cents,
        )
        for line in receipt.lines
        if line.amount_cents > 0
    ]
    return _move_items(items, f"{receipt.purchased_at:%Y-%m}", histories)


def move_sample(histories: Collection[PriceHistory], seed: int) -> TimeMachine | None:
    """Reúne productos al azar, de 40 a 50 €, con su última cantidad y precio.

    No usa bandejas de peso variable, porque su precio siempre es una estimación.
    """
    candidates = [
        history
        for history in histories
        if history.is_food and not history.is_tray and history.date_count >= SAMPLE_MIN_DATES
    ]
    random.Random(seed).shuffle(candidates)

    items: list[_Item] = []
    total_cents = 0
    base_month = _find_months(histories)[-1] if histories else ""
    for history in candidates:
        last = history.prices[-1]
        amount = _estimate(history, last, base_month).amount_cents
        if total_cents + amount > SAMPLE_MAX_CENTS:
            continue
        items.append(_Item(history, last, amount))
        total_cents += amount
        if total_cents >= SAMPLE_MIN_CENTS:
            return _move_items(items, base_month, histories)
    return None


def _move_items(
    items: Sequence[_Item], base_month: str, histories: Collection[PriceHistory]
) -> TimeMachine:
    months = _find_months(histories)
    return TimeMachine(
        base_month=base_month,
        months=months,
        lines=[
            TimeMachineLine(
                product_id=item.history.product_id,
                display_name=item.history.display_name,
                category_id=item.history.category_id,
                quantity_milli=item.price.quantity_milli,
                unit=item.history.unit,
                amount_cents=item.base_cents,
                amounts=[
                    MonthAmount(item.base_cents, AmountSource.PAID)
                    if month == base_month
                    else _estimate(item.history, item.price, month)
                    for month in months
                ],
            )
            for item in items
        ],
    )


def _find_months(histories: Collection[PriceHistory]) -> list[str]:
    purchased = [price.month for history in histories for price in history.prices]
    return list_months(min(purchased), max(purchased))


def _estimate(history: PriceHistory, paid: PaidPrice, month: str) -> MonthAmount:
    """Importe de una línea en otro mes, con la misma cantidad."""
    series = CpiSeries.FOOD if history.is_food else CpiSeries.GENERAL
    if history.is_tray:
        # No se sabe si otra bandeja costó distinto por el precio o por el peso.
        ratio = get_cpi_ratio(series, paid.month, month)
        return MonthAmount(round(paid.amount_cents * ratio), AmountSource.ESTIMATED)

    prices = average_by_month(history)
    target = month_number(month)
    # Si hay dos meses a la misma distancia, se prefiere el anterior.
    nearest = min(prices, key=lambda known: (abs(month_number(known) - target), known))
    ratio = prices[nearest] / paid.price_cents
    is_near = abs(month_number(nearest) - target) <= MAX_MONTHS_TO_PURCHASE
    if is_near or _is_unchanged(prices, month):
        return MonthAmount(round(paid.amount_cents * ratio), AmountSource.PAID)
    ratio *= get_cpi_ratio(series, nearest, month)
    return MonthAmount(round(paid.amount_cents * ratio), AmountSource.ESTIMATED)


def _is_unchanged(prices: dict[str, float], month: str) -> bool:
    """Si costaba lo mismo antes y después, se da por hecho que no cambió entre medias."""
    before = max((known for known in prices if known <= month), default=None)
    after = min((known for known in prices if known >= month), default=None)
    return before is not None and after is not None and prices[before] == prices[after]
