"""Precios pagados por cada producto, preparados para compararlos en el tiempo."""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass, field, replace
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Category, Product, ProductAlias, Receipt, ReceiptLine, ReceiptStatus
from app.parsers.base import ReceiptKind, Unit
from app.services.catalog_sizes import load_size_prices
from app.services.price_formats import number_formats

# Lo que el INE no cuenta como «alimentos y bebidas no alcohólicas».
NOT_FOOD = {"alcohol", "hygiene", "personal_care", "cleaning_home", "other"}


@dataclass(frozen=True)
class PaidPrice:
    purchased_at: datetime
    price_cents: int
    quantity_milli: int
    amount_cents: int

    @property
    def month(self) -> str:
        return f"{self.purchased_at:%Y-%m}"


@dataclass
class PriceHistory:
    """Precios comparables entre sí: misma unidad y mismo formato."""

    product_id: int
    chain: str
    display_name: str
    category_id: int | None
    category_key: str | None
    unit: Unit
    # Bandeja de peso variable: su importe cambia aunque no cambie el precio.
    is_tray: bool
    # Del más antiguo al más reciente.
    prices: list[PaidPrice] = field(default_factory=list)

    @property
    def is_food(self) -> bool:
        return self.category_key is not None and self.category_key not in NOT_FOOD

    @property
    def date_count(self) -> int:
        return len({price.purchased_at.date() for price in self.prices})


def load_price_histories(session: Session) -> list[PriceHistory]:
    query = (
        select(Product, Category.key, ReceiptLine, Receipt.purchased_at)
        .select_from(ReceiptLine)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .join(ReceiptLine.alias)
        .join(Product, Product.id == ProductAlias.product_id)
        .outerjoin(Category, Category.id == Product.category_id)
        .where(
            Receipt.kind == ReceiptKind.PURCHASE,
            Receipt.status != ReceiptStatus.NEEDS_REVIEW,
            ReceiptLine.amount_cents > 0,
        )
        .order_by(Receipt.purchased_at, Receipt.id, ReceiptLine.position)
    )
    histories: dict[tuple[int, Unit], PriceHistory] = {}
    for product, category_key, line, purchased_at in session.execute(query):
        key = (product.id, line.unit)
        if key not in histories:
            histories[key] = PriceHistory(
                product_id=product.id,
                chain=product.chain,
                display_name=product.display_name,
                category_id=product.category_id,
                category_key=category_key,
                unit=line.unit,
                is_tray=product.variable_weight and line.unit is Unit.UNIT,
            )
        histories[key].prices.append(
            PaidPrice(purchased_at, line.unit_price_cents, line.quantity_milli, line.amount_cents)
        )
    size_prices = load_size_prices(session)
    return [
        part
        for history in histories.values()
        for part in split_formats(history, size_prices[history.product_id])
    ]


def split_formats(history: PriceHistory, size_prices: Collection[int] = ()) -> list[PriceHistory]:
    """Separa, por ejemplo, la lata del paquete de seis si se llaman igual."""
    formats = number_formats([price.price_cents for price in history.prices], size_prices)
    parts: defaultdict[int, list[PaidPrice]] = defaultdict(list)
    for price in history.prices:
        parts[formats[price.price_cents]].append(price)
    return [replace(history, prices=prices) for prices in parts.values()]


def average_by_month(history: PriceHistory) -> dict[str, float]:
    """Precio medio de cada mes con compras."""
    prices: defaultdict[str, list[int]] = defaultdict(list)
    for price in history.prices:
        prices[price.month].append(price.price_cents)
    return {month: sum(values) / len(values) for month, values in prices.items()}
