"""Tamaños que vende el catálogo de cada producto con pareja."""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.db.models import CatalogMatch, CatalogProduct


def load_size_prices(session: Session) -> defaultdict[int, list[int]]:
    """Precios de los productos del catálogo que se llaman igual, por producto.

    El catálogo da el mismo nombre a todos los tamaños.
    """
    matched = aliased(CatalogProduct)
    query = (
        select(CatalogMatch.product_id, CatalogProduct.price_cents)
        .join(matched, matched.id == CatalogMatch.catalog_id)
        .join(CatalogProduct, CatalogProduct.name == matched.name)
        .where(CatalogProduct.is_available)
    )
    prices: defaultdict[int, list[int]] = defaultdict(list)
    for product_id, price_cents in session.execute(query):
        prices[product_id].append(price_cents)
    return prices
