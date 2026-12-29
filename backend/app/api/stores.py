"""Tiendas: compras en cada una y posición en el mapa."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.analytics import ReceiptFilterDependency
from app.api.dependencies import GeocoderDependency, SessionDependency
from app.db.models import LocationSource, Receipt, Store
from app.parsers.base import ReceiptKind
from app.parsers.registry import get_supermarket_name
from app.services.analytics import ReceiptFilter
from app.services.geocoding import GeocodingError

router = APIRouter(prefix="/stores")


class StoreResponse(BaseModel):
    id: int
    chain: str
    name: str | None
    # Vacía si el ticket no la trae.
    address: str
    postal_code: str
    city: str
    lat: float | None
    lon: float | None
    location_source: LocationSource | None
    purchase_count: int
    # Gasto neto: las devoluciones restan.
    spent_cents: int


class StorePosition(BaseModel):
    lat: Annotated[float, Field(ge=-90, le=90)]
    lon: Annotated[float, Field(ge=-180, le=180)]


@router.get("")
def list_stores(
    session: SessionDependency, receipt_filter: ReceiptFilterDependency
) -> list[StoreResponse]:
    """Devuelve las tiendas con tickets en el periodo, de más a menos compras."""
    return _load_stores(session, receipt_filter)


@router.patch("/{store_id}")
def update_position(
    store_id: int, position: StorePosition, session: SessionDependency
) -> StoreResponse:
    """Sitúa la tienda donde indique el usuario."""
    store = _get_or_404(session, store_id)
    _set_position(store, position.lat, position.lon, LocationSource.MANUAL)
    session.commit()
    return _load_store(session, store_id)


@router.post("/{store_id}/geocode")
def geocode_store(
    store_id: int, session: SessionDependency, geocoder: GeocoderDependency
) -> StoreResponse:
    """Busca la posición de la tienda. Si ya la tiene, no hace ninguna petición."""
    store = _get_or_404(session, store_id)
    if store.lat is None:
        if not store.address:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Los tickets de esta tienda no traen su dirección. Sitúala a mano.",
            )
        try:
            location = geocoder.find(
                store.address,
                store.postal_code,
                store.city,
                get_supermarket_name(store.chain),
            )
        except GeocodingError as error:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from error
        if location is None:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                "No se ha encontrado esta dirección. Sitúa la tienda a mano.",
            )
        source = LocationSource.NOMINATIM if location.is_exact else LocationSource.APPROXIMATE
        _set_position(store, location.lat, location.lon, source)
        session.commit()
    return _load_store(session, store_id)


def _set_position(store: Store, lat: float, lon: float, source: LocationSource) -> None:
    store.lat = lat
    store.lon = lon
    store.location_source = source
    store.geocoded_at = datetime.now()


def _get_or_404(session: Session, store_id: int) -> Store:
    store = session.get(Store, store_id)
    if store is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esta tienda no existe.")
    return store


def _load_store(session: Session, store_id: int) -> StoreResponse:
    stores = _load_stores(session, ReceiptFilter())
    store = next((store for store in stores if store.id == store_id), None)
    if store is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esta tienda no tiene tickets que cuenten.")
    return store


def _load_stores(session: Session, receipt_filter: ReceiptFilter) -> list[StoreResponse]:
    purchase_count = func.count().filter(Receipt.kind == ReceiptKind.PURCHASE)
    query = (
        select(Store, purchase_count, func.sum(Receipt.total_cents))
        .join(Receipt, Receipt.store_id == Store.id)
        .where(*receipt_filter.as_conditions())
        .group_by(Store.id)
        .order_by(purchase_count.desc(), Store.id)
    )
    return [
        StoreResponse(
            id=store.id,
            chain=store.chain,
            name=store.name,
            address=store.address,
            postal_code=store.postal_code,
            city=store.city,
            lat=store.lat,
            lon=store.lon,
            location_source=store.location_source,
            purchase_count=count,
            spent_cents=spent_cents,
        )
        for store, count, spent_cents in session.execute(query)
    ]
