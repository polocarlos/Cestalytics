"""Consulta, aceptación y borrado de tickets."""

from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import SessionDependency
from app.db.models import (
    Product,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptStatus,
    VatSource,
)
from app.parsers.base import ReceiptKind, Unit, UnitPriceSource
from app.services.products import refresh_derived_data

router = APIRouter(prefix="/receipts")


class ResponseModel(BaseModel):
    """Permite construir la respuesta a partir de un objeto de la base de datos."""

    model_config = ConfigDict(from_attributes=True)


class StoreResponse(ResponseModel):
    id: int
    chain: str
    name: str | None
    address: str
    postal_code: str
    city: str


class LineResponse(ResponseModel):
    product_id: int
    raw_name: str
    quantity_milli: int
    unit: Unit
    unit_price_cents: int
    unit_price_source: UnitPriceSource
    amount_cents: int
    # Nulo si no se ha podido determinar.
    vat_rate_bp: int | None
    vat_source: VatSource | None


class VatResponse(ResponseModel):
    rate_bp: int
    base_cents: int
    tax_cents: int


class FileResponse(ResponseModel):
    file_name: str
    imported_at: datetime


class ReceiptSummary(ResponseModel):
    id: int
    kind: ReceiptKind
    purchased_at: datetime
    total_cents: int
    status: ReceiptStatus
    review_reason: str | None
    store: StoreResponse


class ReceiptCategory(BaseModel):
    # Nulo si el producto está sin clasificar.
    category_id: int | None
    spent_cents: int


class ReceiptListItem(ReceiptSummary):
    line_count: int
    # De mayor a menor importe.
    categories: list[ReceiptCategory]


class ReceiptDetail(ReceiptSummary):
    receipt_number: str
    refund_of_number: str | None
    lines: list[LineResponse]
    vat: list[VatResponse]
    files: list[FileResponse]


@router.get("")
def list_receipts(session: SessionDependency) -> list[ReceiptListItem]:
    """Devuelve todos los tickets, del más reciente al más antiguo."""
    query = (
        select(Receipt)
        .options(joinedload(Receipt.store))
        .order_by(Receipt.purchased_at.desc(), Receipt.id.desc())
    )
    line_counts: defaultdict[int, int] = defaultdict(int)
    categories: defaultdict[int, list[ReceiptCategory]] = defaultdict(list)
    spent = func.sum(ReceiptLine.amount_cents)
    categories_query = (
        select(ReceiptLine.receipt_id, Product.category_id, spent, func.count())
        .join(ReceiptLine.alias)
        .join(Product, Product.id == ProductAlias.product_id)
        .group_by(ReceiptLine.receipt_id, Product.category_id)
        .order_by(spent.desc())
    )
    for receipt_id, category_id, spent_cents, line_count in session.execute(categories_query):
        line_counts[receipt_id] += line_count
        categories[receipt_id].append(
            ReceiptCategory(category_id=category_id, spent_cents=spent_cents)
        )

    return [
        ReceiptListItem(
            **ReceiptSummary.model_validate(receipt).model_dump(),
            line_count=line_counts[receipt.id],
            categories=categories[receipt.id],
        )
        for receipt in session.scalars(query)
    ]


@router.get("/{receipt_id}")
def get_receipt(receipt_id: int, session: SessionDependency) -> ReceiptDetail:
    return ReceiptDetail.model_validate(_get_or_404(session, receipt_id))


@router.post("/{receipt_id}/accept")
def accept_receipt(receipt_id: int, session: SessionDependency) -> ReceiptDetail:
    """Da por bueno un ticket por revisar, para que cuente en los análisis."""
    receipt = _get_or_404(session, receipt_id)
    if receipt.status is not ReceiptStatus.NEEDS_REVIEW:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este ticket no está pendiente de revisión.")
    receipt.status = ReceiptStatus.ACCEPTED
    refresh_derived_data(session)
    session.commit()
    return ReceiptDetail.model_validate(receipt)


@router.delete("/{receipt_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_receipt(receipt_id: int, session: SessionDependency) -> None:
    """Borra el ticket y su registro de ficheros, de modo que se puede volver a subir."""
    session.delete(_get_or_404(session, receipt_id))
    refresh_derived_data(session)
    session.commit()


def _get_or_404(session: Session, receipt_id: int) -> Receipt:
    receipt = session.get(Receipt, receipt_id)
    if receipt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este ticket no existe.")
    return receipt
