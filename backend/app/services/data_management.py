"""Exportación y borrado de todos los datos."""

import csv
import io

from sqlalchemy import Engine, delete, select, text
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.models import (
    CatalogCandidate,
    CatalogDownload,
    CatalogMatch,
    CatalogProduct,
    Category,
    ImportedFile,
    Product,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptVat,
    Store,
)
from app.parsers.registry import get_supermarket_name
from app.services.products import sync_categories

CSV_HEADER = [
    "fecha",
    "supermercado",
    "tienda",
    "factura",
    "estado",
    "nombre_ticket",
    "producto",
    "categoria",
    "cantidad",
    "unidad",
    "precio_unitario",
    "importe",
    "iva_porcentaje",
    "iva_origen",
]
# Una hoja de cálculo interpretaría como fórmula un texto que empiece así.
FORMULA_PREFIXES = ("=", "+", "-", "@")


def export_csv(session: Session) -> str:
    """Devuelve una fila por línea de ticket, con el formato que espera Excel en español."""
    category_names = {category.id: category.name for category in session.scalars(select(Category))}
    query = (
        select(Receipt)
        .options(
            joinedload(Receipt.store),
            selectinload(Receipt.lines)
            .joinedload(ReceiptLine.alias)
            .joinedload(ProductAlias.product),
        )
        .order_by(Receipt.purchased_at, Receipt.id)
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(CSV_HEADER)
    for receipt in session.scalars(query):
        for line in receipt.lines:
            product = line.alias.product
            category_id = product.category_id
            writer.writerow(
                [
                    receipt.purchased_at.strftime("%Y-%m-%d %H:%M"),
                    get_supermarket_name(receipt.store.chain),
                    _protect_text(_describe_store(receipt.store)),
                    receipt.receipt_number,
                    receipt.status.value,
                    _protect_text(line.raw_name),
                    _protect_text(product.display_name),
                    category_names[category_id] if category_id is not None else "",
                    _format_decimal(line.quantity_milli, 3),
                    line.unit.value,
                    _format_decimal(line.unit_price_cents, 2),
                    _format_decimal(line.amount_cents, 2),
                    _format_decimal(line.vat_rate_bp, 2) if line.vat_rate_bp is not None else "",
                    line.vat_source.value if line.vat_source is not None else "",
                ]
            )
    return buffer.getvalue()


def _describe_store(store: Store) -> str:
    return f"{store.address}, {store.city}" if store.address else store.name or store.store_code


def _protect_text(value: str) -> str:
    return f"'{value}" if value.startswith(FORMULA_PREFIXES) else value


def _format_decimal(value: int, decimals: int) -> str:
    """Convierte 1234 con dos decimales en «12,34»."""
    sign = "-" if value < 0 else ""
    whole, fraction = divmod(abs(value), 10**decimals)
    return f"{sign}{whole},{fraction:0{decimals}}"


def delete_all_data(engine: Engine) -> None:
    """Borra tickets, tiendas y correcciones, y recupera las categorías iniciales."""
    with Session(engine) as session, session.begin():
        # El orden respeta las referencias entre tablas.
        for table in (
            ImportedFile,
            ReceiptVat,
            ReceiptLine,
            Receipt,
            Store,
            CatalogCandidate,
            CatalogMatch,
            CatalogProduct,
            CatalogDownload,
            ProductAlias,
            Product,
            Category,
        ):
            session.execute(delete(table))
        sync_categories(session)

    # SQLite deja lo borrado en el fichero hasta que se reescribe.
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text("VACUUM"))
