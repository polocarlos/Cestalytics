"""Catálogo de Mercadona: descarga, parejas dudosas y corrección."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import CatalogClientDependency, SessionDependency
from app.db.models import (
    CatalogCandidate,
    CatalogDownload,
    CatalogMatch,
    CatalogProduct,
    Product,
    ValueSource,
)
from app.parsers.registry import CHAINS_WITH_CATALOG
from app.services.catalog_download import CatalogDownloadError
from app.services.catalog_store import (
    choose_match,
    has_unknown_vat,
    load_matcher,
    refresh_matches,
    replace_catalog,
)
from app.services.products import refresh_vat

router = APIRouter()

MAX_SEARCH_RESULTS = 12


class CatalogProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    packaging: str | None
    price_cents: int
    reference_price_cents: int | None
    reference_unit: str | None
    size_milli: int | None
    size_unit: str | None
    pack_count: int | None
    is_approximate: bool
    is_available: bool


class CatalogStatus(BaseModel):
    published_at: datetime
    downloaded_at: datetime
    product_count: int
    matched_count: int
    pending_count: int


class PendingProduct(BaseModel):
    product_id: int
    # Del más al menos probable.
    candidates: list[CatalogProductResponse]


class ProductMatch(BaseModel):
    product: CatalogProductResponse | None
    # Nulo si no hay pareja clara ni decisión del usuario.
    source: ValueSource | None
    candidates: list[CatalogProductResponse]


class MatchChoice(BaseModel):
    # Nulo si el producto no está en el catálogo.
    catalog_id: str | None


@router.get("/catalog")
def get_catalog(session: SessionDependency) -> CatalogStatus | None:
    """Devuelve null si todavía no se ha descargado."""
    return _load_status(session)


@router.post("/catalog/update")
def update_catalog(session: SessionDependency, client: CatalogClientDependency) -> CatalogStatus:
    """Descarga el catálogo si hay una versión nueva y empareja los productos."""
    current_revision = session.scalar(select(CatalogDownload.revision))
    # Se libera la base de datos mientras dura la descarga.
    session.rollback()
    try:
        version = client.get_latest_version()
        if version.revision != current_revision:
            products = client.download(version)
            replace_catalog(session, version, products)
            refresh_matches(session)
            refresh_vat(session)
            session.commit()
    except CatalogDownloadError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from error
    result = _load_status(session)
    assert result is not None
    return result


@router.get("/catalog/pending")
def list_pending(session: SessionDependency) -> list[PendingProduct]:
    """Productos con varias parejas posibles, para que el usuario decida."""
    pending: dict[int, PendingProduct] = {}
    for product_id, candidate in session.execute(_select_candidates()):
        item = pending.setdefault(product_id, PendingProduct(product_id=product_id, candidates=[]))
        item.candidates.append(CatalogProductResponse.model_validate(candidate))
    return list(pending.values())


@router.get("/catalog/search")
def search_catalog(q: str, session: SessionDependency) -> list[CatalogProductResponse]:
    ids = load_matcher(session).search(q, MAX_SEARCH_RESULTS)
    query = select(CatalogProduct).where(CatalogProduct.id.in_(ids))
    products = {product.id: product for product in session.scalars(query)}
    return [CatalogProductResponse.model_validate(products[catalog_id]) for catalog_id in ids]


@router.get("/products/{product_id}/catalog")
def get_match(product_id: int, session: SessionDependency) -> ProductMatch:
    _check_product(session, product_id)
    return _load_match(session, product_id)


@router.put("/products/{product_id}/catalog")
def set_match(product_id: int, choice: MatchChoice, session: SessionDependency) -> ProductMatch:
    _check_product(session, product_id)
    if choice.catalog_id is not None and session.get(CatalogProduct, choice.catalog_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este producto no está en el catálogo.")
    choose_match(session, product_id, choice.catalog_id)
    # Recalcular el IVA de todos los tickets tarda: solo se hace si puede aportar algo.
    if has_unknown_vat(session, product_id):
        refresh_vat(session)
    session.commit()
    return _load_match(session, product_id)


@router.delete("/products/{product_id}/catalog")
def reset_match(product_id: int, session: SessionDependency) -> ProductMatch:
    """Olvida la decisión del usuario y vuelve a la pareja automática."""
    _check_product(session, product_id)
    match = session.get(CatalogMatch, product_id)
    if match is not None:
        session.delete(match)
        refresh_matches(session)
        refresh_vat(session)
        session.commit()
    return _load_match(session, product_id)


def _check_product(session: Session, product_id: int) -> None:
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este producto no existe.")
    if product.chain not in CHAINS_WITH_CATALOG:
        raise HTTPException(status.HTTP_409_CONFLICT, "Su supermercado no tiene catálogo.")


def _select_candidates() -> Select[int, CatalogProduct]:
    return (
        select(CatalogCandidate.product_id, CatalogProduct)
        .join(CatalogProduct, CatalogProduct.id == CatalogCandidate.catalog_id)
        .order_by(CatalogCandidate.product_id, CatalogCandidate.position)
    )


def _load_status(session: Session) -> CatalogStatus | None:
    download = session.scalars(select(CatalogDownload)).first()
    if download is None:
        return None
    count = select(func.count())
    return CatalogStatus(
        published_at=download.published_at,
        downloaded_at=download.downloaded_at,
        product_count=session.scalar(
            count.select_from(CatalogProduct).where(CatalogProduct.is_available)
        )
        or 0,
        matched_count=session.scalar(
            count.select_from(CatalogMatch).where(CatalogMatch.catalog_id.is_not(None))
        )
        or 0,
        pending_count=session.scalar(select(func.count(CatalogCandidate.product_id.distinct())))
        or 0,
    )


def _load_match(session: Session, product_id: int) -> ProductMatch:
    match = session.get(CatalogMatch, product_id)
    product = (
        session.get(CatalogProduct, match.catalog_id)
        if match is not None and match.catalog_id is not None
        else None
    )
    candidates = session.execute(
        _select_candidates().where(CatalogCandidate.product_id == product_id)
    )
    return ProductMatch(
        product=CatalogProductResponse.model_validate(product) if product is not None else None,
        source=match.source if match is not None else None,
        candidates=[
            CatalogProductResponse.model_validate(candidate) for _, candidate in candidates
        ],
    )
