"""Productos: consulta, correcciones y evolución de precios."""

from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import SessionDependency
from app.db.models import (
    Category,
    Product,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptStatus,
    ValueSource,
)
from app.parsers.base import ReceiptKind, Unit
from app.services.catalog_sizes import load_size_prices
from app.services.price_formats import number_formats
from app.services.products import merge_products, refresh_corrections, split_alias
from app.services.tray_prices import detect_price_change, estimate_typical_price

router = APIRouter(prefix="/products")


class PricePoint(BaseModel):
    receipt_id: int
    purchased_at: datetime
    unit: Unit
    price_cents: int
    # Distingue formatos con el mismo nombre, como una lata y un paquete de seis.
    format: int


class ProductResponse(BaseModel):
    id: int
    chain: str
    display_name: str
    raw_names: list[str]
    category_id: int | None
    category_source: ValueSource
    variable_weight: bool
    variable_weight_source: ValueSource
    # Gasto neto: las devoluciones restan.
    spent_cents: int
    receipt_count: int
    last_purchased_at: datetime | None
    # Cada precio pagado, del más antiguo al más reciente.
    prices: list[PricePoint]


class ProductUpdate(BaseModel):
    """Solo se cambian los campos enviados. Enviar null recupera el valor automático."""

    category_id: int | None = None
    variable_weight: bool | None = None


class MergeRequest(BaseModel):
    source_product_id: int


class UnmergeRequest(BaseModel):
    raw_name: str


class TypicalPriceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    median_cents: int
    low_cents: int
    high_cents: int
    purchase_count: int


class PriceChangeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    percent: float
    is_significant: bool
    group_size: int


class PricesResponse(BaseModel):
    variable_weight: bool
    points: list[PricePoint]
    # Solo para bandejas de peso variable con suficientes compras.
    typical_price: TypicalPriceResponse | None
    price_change: PriceChangeResponse | None


@router.get("")
def list_products(session: SessionDependency) -> list[ProductResponse]:
    """Devuelve los productos comprados, de mayor a menor gasto."""
    return _load_products(session)


@router.patch("/{product_id}")
def update_product(
    product_id: int, changes: ProductUpdate, session: SessionDependency
) -> ProductResponse:
    product = _get_or_404(session, product_id)

    if "category_id" in changes.model_fields_set:
        if changes.category_id is None:
            product.category_source = ValueSource.RULE
        elif session.get(Category, changes.category_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Esta categoría no existe.")
        else:
            product.category_id = changes.category_id
            product.category_source = ValueSource.MANUAL

    if "variable_weight" in changes.model_fields_set:
        if changes.variable_weight is None:
            product.variable_weight_source = ValueSource.RULE
        else:
            product.variable_weight = changes.variable_weight
            product.variable_weight_source = ValueSource.MANUAL

    refresh_corrections(session)
    session.commit()
    return _load_product(session, product_id)


@router.post("/{product_id}/merge")
def merge_product(
    product_id: int, request: MergeRequest, session: SessionDependency
) -> ProductResponse:
    """Une otro producto a este, que conserva su nombre y sus correcciones."""
    target = _get_or_404(session, product_id)
    source = _get_or_404(session, request.source_product_id)
    if target.id == source.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Es el mismo producto.")
    if target.chain != source.chain:
        raise HTTPException(status.HTTP_409_CONFLICT, "Son de supermercados distintos.")

    merge_products(session, target, source)
    refresh_corrections(session)
    session.commit()
    return _load_product(session, product_id)


@router.post("/{product_id}/unmerge")
def unmerge_product(
    product_id: int, request: UnmergeRequest, session: SessionDependency
) -> ProductResponse:
    """Separa uno de los nombres unidos y devuelve el producto nuevo."""
    product = _get_or_404(session, product_id)
    alias = next((alias for alias in product.aliases if alias.raw_name == request.raw_name), None)
    if alias is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este producto no tiene ese nombre.")
    if len(product.aliases) == 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este producto solo tiene un nombre.")

    new_product = split_alias(session, alias)
    refresh_corrections(session)
    session.commit()
    return _load_product(session, new_product.id)


@router.get("/{product_id}/prices")
def get_prices(product_id: int, session: SessionDependency) -> PricesResponse:
    """Devuelve cada precio pagado, del más antiguo al más reciente."""
    product = _get_or_404(session, product_id)
    points = _load_prices(session)[product.id]
    response = PricesResponse(
        variable_weight=product.variable_weight,
        points=points,
        typical_price=None,
        price_change=None,
    )
    if not product.variable_weight:
        return response

    trays = [point for point in points if point.unit is Unit.UNIT]
    tray_prices = [point.price_cents for point in trays if point.format == trays[-1].format]
    typical_price = estimate_typical_price(tray_prices)
    if typical_price is not None:
        response.typical_price = TypicalPriceResponse.model_validate(typical_price)
    price_change = detect_price_change(tray_prices)
    if price_change is not None:
        response.price_change = PriceChangeResponse.model_validate(price_change)
    return response


def _get_or_404(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este producto no existe.")
    return product


def _load_product(session: Session, product_id: int) -> ProductResponse:
    return next(product for product in _load_products(session) if product.id == product_id)


def _load_prices(session: Session) -> defaultdict[int, list[PricePoint]]:
    """Devuelve los precios pagados de cada producto, del más antiguo al más reciente."""
    query = (
        select(
            ProductAlias.product_id,
            Receipt.id,
            Receipt.purchased_at,
            ReceiptLine.unit,
            ReceiptLine.unit_price_cents,
        )
        .select_from(ReceiptLine)
        .join(ReceiptLine.alias)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .where(
            Receipt.kind == ReceiptKind.PURCHASE,
            Receipt.status != ReceiptStatus.NEEDS_REVIEW,
            ReceiptLine.amount_cents > 0,
        )
        .order_by(Receipt.purchased_at, Receipt.id, ReceiptLine.position)
    )
    rows = session.execute(query).all()
    prices_by_unit: defaultdict[tuple[int, Unit], list[int]] = defaultdict(list)
    for product_id, _, _, unit, price_cents in rows:
        prices_by_unit[product_id, unit].append(price_cents)
    size_prices = load_size_prices(session)
    formats = {
        (product_id, unit): number_formats(values, size_prices[product_id])
        for (product_id, unit), values in prices_by_unit.items()
    }

    prices: defaultdict[int, list[PricePoint]] = defaultdict(list)
    for product_id, receipt_id, purchased_at, unit, price_cents in rows:
        prices[product_id].append(
            PricePoint(
                receipt_id=receipt_id,
                purchased_at=purchased_at,
                unit=unit,
                price_cents=price_cents,
                format=formats[product_id, unit][price_cents],
            )
        )
    return prices


def _load_products(session: Session) -> list[ProductResponse]:
    # Los tickets por revisar no cuentan. Los productos sin compras se conservan
    # en la base de datos, con sus correcciones, pero no se muestran.
    query = (
        select(
            Product,
            func.sum(ReceiptLine.amount_cents),
            func.count(Receipt.id.distinct()),
            func.max(Receipt.purchased_at),
        )
        .join(Product.aliases)
        .join(ReceiptLine, ReceiptLine.alias_id == ProductAlias.id)
        .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
        .where(Receipt.status != ReceiptStatus.NEEDS_REVIEW)
        .group_by(Product.id)
        .order_by(func.sum(ReceiptLine.amount_cents).desc(), Product.id)
        .options(selectinload(Product.aliases))
    )
    prices = _load_prices(session)
    return [
        ProductResponse(
            id=product.id,
            chain=product.chain,
            display_name=product.display_name,
            raw_names=[alias.raw_name for alias in product.aliases],
            category_id=product.category_id,
            category_source=product.category_source,
            variable_weight=product.variable_weight,
            variable_weight_source=product.variable_weight_source,
            spent_cents=spent_cents,
            receipt_count=receipt_count,
            last_purchased_at=last_purchased_at,
            prices=prices[product.id],
        )
        for product, spent_cents, receipt_count, last_purchased_at in session.execute(query)
    ]
