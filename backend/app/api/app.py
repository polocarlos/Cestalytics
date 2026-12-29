"""API completa sobre una base de datos.

La aplicación crea dos: una para los datos del usuario y otra para la demo. Como
cada una tiene su propia base de datos, no se pueden mezclar.
"""

from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.api import (
    analytics,
    catalog,
    categories,
    data,
    health,
    imports,
    prices,
    products,
    receipts,
    stores,
    supermarkets,
)
from app.db.database import apply_migrations, create_database_engine
from app.services.catalog_download import CatalogClient
from app.services.geocoding import Geocoder
from app.services.importer import ReceiptImporter
from app.services.pdf_text import PdfTextReader
from app.services.products import refresh_derived_data, sync_categories


def create_api(title: str) -> FastAPI:
    api = FastAPI(title=title, redoc_url=None)
    for module in (
        health,
        imports,
        receipts,
        products,
        categories,
        catalog,
        analytics,
        prices,
        stores,
        supermarkets,
        data,
    ):
        api.include_router(module.router)
    return api


def open_database(
    api: FastAPI,
    database_path: Path,
    pdf_reader: PdfTextReader,
    geocoder: Geocoder,
    catalog_client: CatalogClient,
) -> None:
    """Prepara la base de datos y los servicios que usan las rutas."""
    engine = create_database_engine(database_path)
    apply_migrations(engine)
    # Una versión nueva puede traer categorías o reglas distintas.
    with Session(engine) as session, session.begin():
        sync_categories(session)
        refresh_derived_data(session)

    api.state.engine = engine
    api.state.geocoder = geocoder
    api.state.catalog_client = catalog_client
    api.state.importer = ReceiptImporter(engine, pdf_reader)
