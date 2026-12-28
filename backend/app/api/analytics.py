"""Análisis de gasto, cesta, IVA y precios."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import SessionDependency
from app.services import analytics
from app.services.analytics import (
    CategorySpending,
    Essentials,
    Period,
    ProductPriceChange,
    Summary,
    VatTotal,
)

router = APIRouter(prefix="/analytics")


def get_period(start: date | None = None, end: date | None = None) -> Period:
    return Period(start, end)


PeriodDependency = Annotated[Period, Depends(get_period)]


@router.get("/summary")
def get_summary(session: SessionDependency, period: PeriodDependency) -> Summary:
    return analytics.get_summary(session, period)


@router.get("/basket")
def get_basket(session: SessionDependency, period: PeriodDependency) -> list[CategorySpending]:
    return analytics.get_spending_by_category(session, period)


@router.get("/essentials")
def get_essentials(session: SessionDependency, period: PeriodDependency) -> Essentials:
    return analytics.get_essentials(session, period)


@router.get("/vat")
def get_vat(session: SessionDependency, period: PeriodDependency) -> list[VatTotal]:
    return analytics.get_vat_totals(session, period)


@router.get("/price-changes")
def get_price_changes(
    session: SessionDependency, period: PeriodDependency
) -> list[ProductPriceChange]:
    return analytics.get_price_changes(session, period)
