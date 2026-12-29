"""Consultas de los análisis.

Los tickets por revisar no cuentan. Las devoluciones restan gasto, pero no son
compras. Los meses sin tickets no aparecen: no equivalen a un gasto de cero.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Category,
    Product,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptStatus,
    ReceiptVat,
    Store,
)
from app.parsers.base import ReceiptKind, Unit
from app.services.catalog_sizes import load_size_prices
from app.services.price_formats import number_formats
from app.services.tray_prices import detect_price_change

MIN_DATES_FOR_CHANGE = 3
MONTH = func.strftime("%Y-%m", Receipt.purchased_at)


@dataclass(frozen=True)
class ReceiptFilter:
    """Tickets que cuentan en un análisis. None significa sin límite."""

    # Fechas incluidas.
    start: date | None = None
    end: date | None = None
    # Clave de un supermercado.
    chain: str | None = None

    def as_conditions(self) -> list[ColumnElement[bool]]:
        filters: list[ColumnElement[bool]] = [Receipt.status != ReceiptStatus.NEEDS_REVIEW]
        if self.start is not None:
            filters.append(Receipt.purchased_at >= datetime.combine(self.start, time.min))
        if self.end is not None:
            next_day = self.end + timedelta(days=1)
            filters.append(Receipt.purchased_at < datetime.combine(next_day, time.min))
        if self.chain is not None:
            stores = select(Store.id).where(Store.chain == self.chain)
            filters.append(Receipt.store_id.in_(stores))
        return filters


@dataclass(frozen=True)
class MonthSummary:
    # «2026-11»
    month: str
    spent_cents: int
    purchase_count: int


@dataclass(frozen=True)
class ChainSummary:
    chain: str
    spent_cents: int
    purchase_count: int


@dataclass(frozen=True)
class Summary:
    spent_cents: int
    purchase_count: int
    average_purchase_cents: int | None
    needs_review_count: int
    months: list[MonthSummary]
    # De mayor a menor gasto.
    chains: list[ChainSummary]


@dataclass
class CategorySpending:
    # None reúne los productos sin clasificar.
    category_id: int | None
    name: str
    group_name: str
    is_essential: bool
    spent_cents: int = 0
    cents_by_month: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class MonthEssentials:
    month: str
    essential_cents: int
    spent_cents: int


@dataclass(frozen=True)
class Essentials:
    essential_cents: int
    unclassified_cents: int
    spent_cents: int
    months: list[MonthEssentials]


@dataclass(frozen=True)
class VatTotal:
    rate_bp: int
    base_cents: int
    tax_cents: int


@dataclass(frozen=True)
class ProductPriceChange:
    product_id: int
    display_name: str
    unit: Unit
    percent: float
    # Nulos en las bandejas de peso variable, donde se comparan grupos de compras.
    first_price_cents: int | None
    last_price_cents: int | None
    first_date: date
    last_date: date


def get_summary(session: Session, receipt_filter: ReceiptFilter) -> Summary:
    is_purchase = Receipt.kind == ReceiptKind.PURCHASE
    query = (
        select(
            MONTH,
            func.sum(Receipt.total_cents),
            func.count().filter(is_purchase),
            func.coalesce(func.sum(Receipt.total_cents).filter(is_purchase), 0),
        )
        .where(*receipt_filter.as_conditions())
        .group_by(MONTH)
        .order_by(MONTH)
    )
    rows = session.execute(query).all()
    purchase_count = sum(count for _, _, count, _ in rows)
    purchase_cents = sum(cents for _, _, _, cents in rows)
    needs_review_count = session.scalar(
        select(func.count())
        .select_from(Receipt)
        .where(Receipt.status == ReceiptStatus.NEEDS_REVIEW)
    )
    return Summary(
        spent_cents=sum(spent for _, spent, _, _ in rows),
        purchase_count=purchase_count,
        average_purchase_cents=round(purchase_cents / purchase_count) if purchase_count else None,
        needs_review_count=needs_review_count or 0,
        months=[MonthSummary(month, spent, count) for month, spent, count, _ in rows],
        chains=_get_spending_by_chain(session, receipt_filter),
    )


def _get_spending_by_chain(session: Session, receipt_filter: ReceiptFilter) -> list[ChainSummary]:
    spent = func.sum(Receipt.total_cents)
    purchase_count = func.count().filter(Receipt.kind == ReceiptKind.PURCHASE)
    query = (
        select(Store.chain, spent, purchase_count)
        .join(Receipt, Receipt.store_id == Store.id)
        .where(*receipt_filter.as_conditions())
        .group_by(Store.chain)
        .order_by(spent.desc())
    )
    return [ChainSummary(chain, cents, count) for chain, cents, count in session.execute(query)]


def get_spending_by_category(
    session: Session, receipt_filter: ReceiptFilter
) -> list[CategorySpending]:
    """Devuelve el gasto por categoría, de mayor a menor."""
    query = (
        select(Category, MONTH, func.sum(ReceiptLine.amount_cents))
        .select_from(ReceiptLine)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .join(ReceiptLine.alias)
        .join(ProductAlias.product)
        .outerjoin(Category, Category.id == Product.category_id)
        .where(*receipt_filter.as_conditions())
        .group_by(Category.id, MONTH)
        .order_by(MONTH)
    )
    spending: dict[int | None, CategorySpending] = {}
    for category, month, cents in session.execute(query):
        category_id = category.id if category is not None else None
        if category_id not in spending:
            spending[category_id] = _create_category_spending(category)
        spending[category_id].spent_cents += cents
        spending[category_id].cents_by_month[month] = cents
    return sorted(spending.values(), key=lambda item: item.spent_cents, reverse=True)


def _create_category_spending(category: Category | None) -> CategorySpending:
    if category is None:
        return CategorySpending(None, "Sin clasificar", "Sin clasificar", is_essential=False)
    return CategorySpending(category.id, category.name, category.group_name, category.is_essential)


def get_essentials(session: Session, receipt_filter: ReceiptFilter) -> Essentials:
    categories = get_spending_by_category(session, receipt_filter)
    essential_by_month: defaultdict[str, int] = defaultdict(int)
    spent_by_month: defaultdict[str, int] = defaultdict(int)
    for category in categories:
        for month, cents in category.cents_by_month.items():
            spent_by_month[month] += cents
            if category.is_essential:
                essential_by_month[month] += cents

    return Essentials(
        essential_cents=sum(essential_by_month.values()),
        unclassified_cents=sum(c.spent_cents for c in categories if c.category_id is None),
        spent_cents=sum(spent_by_month.values()),
        months=[
            MonthEssentials(month, essential_by_month[month], spent_by_month[month])
            for month in sorted(spent_by_month)
        ],
    )


def get_vat_totals(session: Session, receipt_filter: ReceiptFilter) -> list[VatTotal]:
    """Suma el IVA impreso en los tickets. Es un dato exacto."""
    query = (
        select(ReceiptVat.rate_bp, func.sum(ReceiptVat.base_cents), func.sum(ReceiptVat.tax_cents))
        .join(Receipt, Receipt.id == ReceiptVat.receipt_id)
        .where(*receipt_filter.as_conditions())
        .group_by(ReceiptVat.rate_bp)
        .order_by(ReceiptVat.rate_bp)
    )
    return [VatTotal(rate, base, tax) for rate, base, tax in session.execute(query)]


def get_price_changes(session: Session, receipt_filter: ReceiptFilter) -> list[ProductPriceChange]:
    """Devuelve los productos cuyo precio ha cambiado, de mayor subida a mayor bajada.

    En los productos de precio fijo se compara la primera compra con la última.
    Las bandejas de peso variable solo aparecen si el cambio es significativo.
    """
    query = (
        select(Product, ReceiptLine.unit, Receipt.purchased_at, ReceiptLine.unit_price_cents)
        .select_from(ReceiptLine)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .join(ReceiptLine.alias)
        .join(ProductAlias.product)
        .where(
            *receipt_filter.as_conditions(),
            Receipt.kind == ReceiptKind.PURCHASE,
            ReceiptLine.amount_cents > 0,
        )
        .order_by(Receipt.purchased_at, Receipt.id, ReceiptLine.position)
    )
    prices: defaultdict[tuple[int, Unit], list[tuple[date, int]]] = defaultdict(list)
    products: dict[int, Product] = {}
    for product, unit, purchased_at, price_cents in session.execute(query):
        products[product.id] = product
        prices[product.id, unit].append((purchased_at.date(), price_cents))

    size_prices = load_size_prices(session)
    changes = []
    for (product_id, unit), observations in prices.items():
        change = _compare_prices(products[product_id], unit, observations, size_prices[product_id])
        if change is not None and change.percent != 0:
            changes.append(change)
    return sorted(changes, key=lambda change: change.percent, reverse=True)


def _compare_prices(
    product: Product,
    unit: Unit,
    observations: Sequence[tuple[date, int]],
    size_prices: Sequence[int],
) -> ProductPriceChange | None:
    # Solo se compara el formato de la última compra, no una lata con un paquete.
    formats = number_formats([price for _, price in observations], size_prices)
    current_format = formats[observations[-1][1]]
    observations = [item for item in observations if formats[item[1]] == current_format]
    if len({day for day, _ in observations}) < MIN_DATES_FOR_CHANGE:
        return None
    printed_prices: tuple[int, int] | None = None
    first_date, first_price = observations[0]
    last_date, last_price = observations[-1]

    if product.variable_weight and unit is Unit.UNIT:
        tray_change = detect_price_change([price for _, price in observations])
        if tray_change is None or not tray_change.is_significant:
            return None
        percent = tray_change.percent
    else:
        percent = round(100 * (last_price / first_price - 1), 1)
        printed_prices = (first_price, last_price)

    return ProductPriceChange(
        product_id=product.id,
        display_name=product.display_name,
        unit=unit,
        percent=percent,
        first_price_cents=printed_prices[0] if printed_prices else None,
        last_price_cents=printed_prices[1] if printed_prices else None,
        first_date=first_date,
        last_date=last_date,
    )
