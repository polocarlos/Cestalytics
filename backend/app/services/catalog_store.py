"""Catálogo guardado en la base de datos y parejas de cada producto."""

from collections.abc import Iterable
from dataclasses import asdict
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.db.models import (
    CatalogCandidate,
    CatalogDownload,
    CatalogMatch,
    CatalogProduct,
    ProductAlias,
    ReceiptLine,
    ValueSource,
)
from app.parsers.base import Unit
from app.parsers.registry import CHAINS_WITH_CATALOG
from app.services.catalog_download import CatalogVersion, DownloadedProduct
from app.services.catalog_matching import CatalogEntry, CatalogMatcher, TicketProduct
from app.services.price_history import PriceHistory, load_price_histories


def replace_catalog(
    session: Session, version: CatalogVersion, products: Iterable[DownloadedProduct]
) -> None:
    """Guarda el catálogo nuevo. Conserva lo que el usuario eligió, aunque ya no se venda."""
    session.execute(delete(CatalogCandidate))
    session.execute(delete(CatalogMatch).where(CatalogMatch.source == ValueSource.RULE))
    session.execute(update(CatalogProduct).values(is_available=False))

    rows = [{**asdict(product), "is_available": True} for product in products]
    statement = insert(CatalogProduct)
    new_values = {column: statement.excluded[column] for column in rows[0] if column != "id"}
    session.execute(
        statement.on_conflict_do_update(index_elements=["id"], set_=new_values),
        rows,
    )
    chosen = select(CatalogMatch.catalog_id).where(CatalogMatch.catalog_id.is_not(None))
    session.execute(
        delete(CatalogProduct).where(
            CatalogProduct.is_available.is_(False), CatalogProduct.id.not_in(chosen)
        )
    )
    session.execute(delete(CatalogDownload))
    session.add(
        CatalogDownload(
            revision=version.revision,
            published_at=version.published_at,
            downloaded_at=datetime.now(),
        )
    )
    session.flush()


def refresh_matches(session: Session) -> None:
    """Vuelve a emparejar todos los productos, salvo los que decidió el usuario."""
    session.flush()
    session.execute(delete(CatalogCandidate))
    session.execute(delete(CatalogMatch).where(CatalogMatch.source == ValueSource.RULE))
    if session.scalar(select(func.count()).select_from(CatalogProduct)) == 0:
        return

    matcher = load_matcher(session)
    decided = set(session.scalars(select(CatalogMatch.product_id)))
    for product in _load_ticket_products(session):
        if product.id in decided:
            continue
        result = matcher.match(product)
        if result.is_clear:
            session.add(
                CatalogMatch(
                    product_id=product.id,
                    catalog_id=result.candidate_ids[0],
                    source=ValueSource.RULE,
                )
            )
            continue
        for position, catalog_id in enumerate(result.candidate_ids):
            session.add(
                CatalogCandidate(product_id=product.id, position=position, catalog_id=catalog_id)
            )
    session.flush()


def choose_match(session: Session, product_id: int, catalog_id: str | None) -> None:
    """Guarda la decisión del usuario. Sin «catalog_id», el producto no tiene pareja."""
    session.execute(delete(CatalogCandidate).where(CatalogCandidate.product_id == product_id))
    session.merge(
        CatalogMatch(product_id=product_id, catalog_id=catalog_id, source=ValueSource.MANUAL)
    )
    session.flush()


def load_matcher(session: Session) -> CatalogMatcher:
    query = select(CatalogProduct).where(CatalogProduct.is_available)
    return CatalogMatcher(
        CatalogEntry(
            id=product.id,
            name=product.name,
            section=product.section,
            packaging=product.packaging,
            price_cents=product.price_cents,
            kilo_price_cents=(
                product.reference_price_cents if product.reference_unit == "kg" else None
            ),
            size_milli=product.size_milli,
            pack_count=product.pack_count,
        )
        for product in session.scalars(query)
    )


def load_catalog_vat_rates(session: Session) -> dict[int, int]:
    """Tipo de IVA actual de cada nombre del ticket que tiene pareja."""
    query = (
        select(ProductAlias.id, CatalogProduct.vat_rate_bp)
        .join(CatalogMatch, CatalogMatch.product_id == ProductAlias.product_id)
        .join(CatalogProduct, CatalogProduct.id == CatalogMatch.catalog_id)
    )
    return {alias_id: rate for alias_id, rate in session.execute(query) if rate is not None}


def has_unknown_vat(session: Session, product_id: int) -> bool:
    query = (
        select(ReceiptLine.id)
        .join(ReceiptLine.alias)
        .where(ProductAlias.product_id == product_id, ReceiptLine.vat_rate_bp.is_(None))
    )
    return session.scalars(query.limit(1)).first() is not None


def _load_ticket_products(session: Session) -> list[TicketProduct]:
    names: dict[int, str] = {}
    for alias in session.scalars(select(ProductAlias).order_by(ProductAlias.id)):
        names.setdefault(alias.product_id, alias.raw_name)

    # De cada producto se usa lo último que se compró.
    latest: dict[int, PriceHistory] = {}
    for history in load_price_histories(session):
        if history.chain not in CHAINS_WITH_CATALOG:
            continue
        known = latest.get(history.product_id)
        if known is None or history.prices[-1].purchased_at > known.prices[-1].purchased_at:
            latest[history.product_id] = history
    return [
        TicketProduct(
            id=product_id,
            raw_name=names[product_id],
            category_key=history.category_key,
            last_price_cents=history.prices[-1].price_cents,
            is_per_kilo=history.unit is Unit.KILOGRAM,
            is_tray=history.is_tray,
        )
        for product_id, history in latest.items()
    ]
