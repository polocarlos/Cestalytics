"""Consulta, aceptación y borrado de tickets."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import SessionDependency
from app.db.models import Receipt, ReceiptStatus, VatSource
from app.parsers.base import ReceiptKind, Unit, UnitPriceSource
from app.services.products import refresh_derived_data

router = APIRouter(prefix="/receipts")


class ResponseModel(BaseModel):
    """Permite construir la respuesta a partir de un objeto de la base de datos."""

    model_config = ConfigDict(from_attributes=True)


class StoreResponse(ResponseModel):
    id: int
    chain: str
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


class ReceiptDetail(ReceiptSummary):
    receipt_number: str
    refund_of_number: str | None
    lines: list[LineResponse]
    vat: list[VatResponse]
    files: list[FileResponse]


@router.get("")
def list_receipts(session: SessionDependency) -> list[ReceiptSummary]:
    """Devuelve todos los tickets, del más reciente al más antiguo."""
    query = (
        select(Receipt)
        .options(joinedload(Receipt.store))
        .order_by(Receipt.purchased_at.desc(), Receipt.id.desc())
    )
    return [ReceiptSummary.model_validate(receipt) for receipt in session.scalars(query)]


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
