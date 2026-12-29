"""Índice de precios personal y compras trasladadas a otra fecha."""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import SessionDependency
from app.db.models import Receipt, ReceiptStatus
from app.parsers.base import ReceiptKind
from app.services.price_history import load_price_histories
from app.services.price_index import PriceIndex, calculate_price_index
from app.services.time_machine import TimeMachine, move_receipt, move_sample

router = APIRouter(prefix="/prices")


@router.get("/index")
def get_price_index(session: SessionDependency) -> PriceIndex | None:
    """Devuelve null si todavía no hay compras suficientes."""
    return calculate_price_index(load_price_histories(session))


@router.get("/receipts/{receipt_id}")
def get_receipt_in_time(receipt_id: int, session: SessionDependency) -> TimeMachine:
    receipt = session.get(Receipt, receipt_id)
    if receipt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este ticket no existe.")
    if receipt.kind is not ReceiptKind.PURCHASE or receipt.status is ReceiptStatus.NEEDS_REVIEW:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Solo se pueden comparar compras ya revisadas."
        )
    return move_receipt(receipt, load_price_histories(session))


@router.get("/sample")
def get_sample_in_time(seed: int, session: SessionDependency) -> TimeMachine | None:
    """La misma semilla da siempre la misma compra. Null si no se llega a 40 €."""
    return move_sample(load_price_histories(session), seed)
