"""Supermercados admitidos y cuántos tickets hay de cada uno."""

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.dependencies import SessionDependency
from app.db.models import Receipt, Store
from app.parsers.registry import SUPERMARKETS

router = APIRouter(prefix="/supermarkets")


class SupermarketResponse(BaseModel):
    key: str
    name: str
    has_catalog: bool
    receipt_count: int


@router.get("")
def list_supermarkets(session: SessionDependency) -> list[SupermarketResponse]:
    query = (
        select(Store.chain, func.count())
        .join(Receipt, Receipt.store_id == Store.id)
        .group_by(Store.chain)
    )
    receipt_counts = {chain: count for chain, count in session.execute(query)}
    return [
        SupermarketResponse(
            key=market.key,
            name=market.name,
            has_catalog=market.has_catalog,
            receipt_count=receipt_counts.get(market.key, 0),
        )
        for market in SUPERMARKETS
    ]
