"""Análisis de gasto, cesta, IVA y precios."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import SessionDependency
from app.services import analytics
from app.services.analytics import (
    CategorySpending,
    Essentials,
    ProductPriceChange,
    ReceiptFilter,
    Summary,
    VatTotal,
)

router = APIRouter(prefix="/analytics")


def get_receipt_filter(
    start: date | None = None, end: date | None = None, chain: str | None = None
) -> ReceiptFilter:
    return ReceiptFilter(start, end, chain)


ReceiptFilterDependency = Annotated[ReceiptFilter, Depends(get_receipt_filter)]


@router.get("/summary")
def get_summary(session: SessionDependency, receipt_filter: ReceiptFilterDependency) -> Summary:
    return analytics.get_summary(session, receipt_filter)


@router.get("/basket")
def get_basket(
    session: SessionDependency, receipt_filter: ReceiptFilterDependency
) -> list[CategorySpending]:
    return analytics.get_spending_by_category(session, receipt_filter)


@router.get("/essentials")
def get_essentials(
    session: SessionDependency, receipt_filter: ReceiptFilterDependency
) -> Essentials:
    return analytics.get_essentials(session, receipt_filter)


@router.get("/vat")
def get_vat(session: SessionDependency, receipt_filter: ReceiptFilterDependency) -> list[VatTotal]:
    return analytics.get_vat_totals(session, receipt_filter)


@router.get("/price-changes")
def get_price_changes(
    session: SessionDependency, receipt_filter: ReceiptFilterDependency
) -> list[ProductPriceChange]:
    return analytics.get_price_changes(session, receipt_filter)
