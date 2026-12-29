"""Productos: creación, unión de nombres y datos que se recalculan solos."""

from collections import defaultdict
from collections.abc import Collection
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.categorization.catalog import find_category_key, load_catalog
from app.db.models import (
    Category,
    Product,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptStatus,
    ValueSource,
    VatSource,
)
from app.parsers.base import ReceiptKind, Unit
from app.services.catalog_store import load_catalog_vat_rates, refresh_matches
from app.services.tray_prices import PriceObservation, has_variable_weight
from app.services.vat import get_tax_period, infer_rate, solve_vat


def sync_categories(session: Session) -> None:
    """Copia el catálogo a la base de datos, sin tocar lo que el usuario cambió."""
    existing = {category.key: category for category in session.scalars(select(Category))}
    for position, entry in enumerate(load_catalog()):
        category = existing.get(entry.key)
        if category is None:
            category = Category(key=entry.key, is_essential=entry.essential)
            session.add(category)
        category.name = entry.name
        category.group_name = entry.group
        category.sort_order = position
    session.flush()


def find_or_create_aliases(
    session: Session, chain: str, raw_names: Collection[str]
) -> dict[str, ProductAlias]:
    query = select(ProductAlias).where(
        ProductAlias.chain == chain, ProductAlias.raw_name.in_(raw_names)
    )
    aliases = {alias.raw_name: alias for alias in session.scalars(query)}
    for raw_name in raw_names:
        if raw_name not in aliases:
            alias = ProductAlias(chain=chain, raw_name=raw_name)
            alias.product = _create_product(chain, raw_name)
            session.add(alias)
            aliases[raw_name] = alias
    session.flush()
    return aliases


def _create_product(chain: str, raw_name: str) -> Product:
    return Product(
        chain=chain,
        display_name=raw_name.capitalize(),
        category_source=ValueSource.RULE,
        variable_weight=False,
        variable_weight_source=ValueSource.RULE,
    )


def merge_products(session: Session, target: Product, source: Product) -> None:
    """Pasa los nombres de un producto a otro. Los tickets no cambian."""
    for alias in list(source.aliases):
        alias.product = target
    session.flush()
    session.delete(source)
    session.flush()


def split_alias(session: Session, alias: ProductAlias) -> Product:
    """Convierte un nombre unido en un producto propio."""
    product = _create_product(alias.chain, alias.raw_name)
    session.add(product)
    alias.product = product
    session.flush()
    return product


def refresh_derived_data(session: Session) -> None:
    """Recalcula todo lo que depende de las reglas o del conjunto de los tickets."""
    refresh_corrections(session)
    refresh_matches(session)
    refresh_vat(session)
    session.flush()


def refresh_corrections(session: Session) -> None:
    """Recalcula solo lo que cambia al corregir o unir productos."""
    session.flush()
    _refresh_categories(session)
    _refresh_variable_weight(session)
    session.flush()


def _refresh_categories(session: Session) -> None:
    category_ids = {category.key: category.id for category in session.scalars(select(Category))}
    query = (
        select(Product)
        .where(Product.category_source == ValueSource.RULE)
        .options(selectinload(Product.aliases))
    )
    for product in session.scalars(query):
        # Si hay varios nombres unidos, decide el primero que se reconozca.
        keys = (find_category_key(alias.raw_name) for alias in product.aliases)
        key = next((key for key in keys if key is not None), None)
        product.category_id = category_ids[key] if key is not None else None


def _refresh_variable_weight(session: Session) -> None:
    observations = load_unit_prices(session)
    query = select(Product).where(Product.variable_weight_source == ValueSource.RULE)
    for product in session.scalars(query):
        product.variable_weight = has_variable_weight(observations[product.id])


def load_unit_prices(session: Session) -> defaultdict[int, list[PriceObservation]]:
    """Precios de lo comprado por unidad, por producto y en orden de compra."""
    query = (
        select(
            ProductAlias.product_id,
            Receipt.purchased_at,
            Receipt.store_id,
            ReceiptLine.unit_price_cents,
        )
        .join(ReceiptLine.alias)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .where(
            Receipt.kind == ReceiptKind.PURCHASE,
            Receipt.status != ReceiptStatus.NEEDS_REVIEW,
            ReceiptLine.unit == Unit.UNIT,
            ReceiptLine.amount_cents > 0,
        )
        .order_by(Receipt.purchased_at, Receipt.id, ReceiptLine.position)
    )
    observations: defaultdict[int, list[PriceObservation]] = defaultdict(list)
    for product_id, purchased_at, store_id, price_cents in session.execute(query):
        observations[product_id].append(PriceObservation(purchased_at, store_id, price_cents))
    return observations


def refresh_vat(session: Session) -> None:
    """Calcula el IVA de cada línea: demostrado, deducido o tomado del catálogo."""
    query = (
        select(Receipt)
        .options(selectinload(Receipt.lines), selectinload(Receipt.vat))
        .order_by(Receipt.purchased_at, Receipt.id)
    )
    receipts = list(session.scalars(query))

    # Paso 1: lo que demuestra cada ticket por sí solo.
    proven_by_receipt: dict[int, dict[int, int]] = {}
    evidence: defaultdict[int, list[tuple[date, int]]] = defaultdict(list)
    for receipt in receipts:
        proven = _solve_receipt(receipt, known_rates={}) or {}
        proven_by_receipt[receipt.id] = proven
        for alias_id, rate in proven.items():
            evidence[alias_id].append((receipt.purchased_at.date(), rate))

    # El catálogo solo conoce los tipos de hoy.
    catalog_rates = load_catalog_vat_rates(session)
    current_period = get_tax_period(date.today())

    # Paso 2: lo que se deduce de otros tickets, solo si el ticket sigue cuadrando.
    # Paso 3: lo que falte se busca en el catálogo, con la misma condición.
    for receipt in receipts:
        proven = proven_by_receipt[receipt.id]
        inferred = _infer_missing_rates(receipt, proven, evidence)
        from_catalog: dict[int, int] = {}
        if get_tax_period(receipt.purchased_at.date()) == current_period:
            from_catalog = _complete_rates(receipt, proven | inferred, catalog_rates)
        for line in receipt.lines:
            if line.alias_id in proven:
                line.vat_rate_bp = proven[line.alias_id]
                line.vat_source = VatSource.PROVEN
            elif line.alias_id in inferred:
                line.vat_rate_bp = inferred[line.alias_id]
                line.vat_source = VatSource.INFERRED
            elif line.alias_id in from_catalog:
                line.vat_rate_bp = from_catalog[line.alias_id]
                line.vat_source = VatSource.CATALOG
            else:
                line.vat_rate_bp = None
                line.vat_source = None


def _infer_missing_rates(
    receipt: Receipt, proven: dict[int, int], evidence: dict[int, list[tuple[date, int]]]
) -> dict[int, int]:
    known_rates = dict(proven)
    for alias_id in {line.alias_id for line in receipt.lines} - proven.keys():
        rate = infer_rate(evidence.get(alias_id, []), receipt.purchased_at.date())
        if rate is not None:
            known_rates[alias_id] = rate
    if len(known_rates) == len(proven):
        return {}
    return _solve_receipt(receipt, known_rates) or {}


def _complete_rates(
    receipt: Receipt, solved_rates: dict[int, int], catalog_rates: dict[int, int]
) -> dict[int, int]:
    missing = {line.alias_id for line in receipt.lines} - solved_rates.keys()
    found = {alias_id: catalog_rates[alias_id] for alias_id in missing & catalog_rates.keys()}
    if not found:
        return {}
    return _solve_receipt(receipt, solved_rates | found) or {}


def _solve_receipt(receipt: Receipt, known_rates: dict[int, int]) -> dict[int, int] | None:
    # Las líneas con el mismo nombre comparten tipo, así que se suman.
    amounts: defaultdict[int, int] = defaultdict(int)
    for line in receipt.lines:
        amounts[line.alias_id] += line.amount_cents
    totals = {vat.rate_bp: vat.base_cents + vat.tax_cents for vat in receipt.vat}
    return solve_vat(amounts, totals, known_rates) if amounts else None
