"""Punto de entrada: une la API, la base de datos y la web compilada."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import analytics, categories, data, health, imports, products, receipts, stores
from app.api.security import LOCAL_HOSTS, LocalOriginMiddleware
from app.db.database import apply_migrations, create_database_engine
from app.services.geocoding import Geocoder
from app.services.importer import ReceiptImporter
from app.services.pdf_text import PdfTextReader
from app.services.products import refresh_derived_data, sync_categories
from app.settings import Settings, load_settings


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_database_engine(settings.database_path)
        apply_migrations(engine)
        # Una versión nueva puede traer categorías o reglas distintas.
        with Session(engine) as session, session.begin():
            sync_categories(session)
            refresh_derived_data(session)
        pdf_reader = PdfTextReader()
        app.state.engine = engine
        app.state.geocoder = Geocoder(settings.nominatim_url)
        app.state.importer = ReceiptImporter(engine, pdf_reader)
        yield
        pdf_reader.close()
        engine.dispose()

    app = FastAPI(
        title="Cestalytics",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.add_middleware(LocalOriginMiddleware)
    # Impide que una web externa llegue a la app apuntando su dominio a 127.0.0.1.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL_HOSTS))
    app.include_router(health.router, prefix="/api")
    app.include_router(imports.router, prefix="/api")
    app.include_router(receipts.router, prefix="/api")
    app.include_router(products.router, prefix="/api")
    app.include_router(categories.router, prefix="/api")
    app.include_router(analytics.router, prefix="/api")
    app.include_router(stores.router, prefix="/api")
    app.include_router(data.router, prefix="/api")

    # Va al final porque "/" captura cualquier ruta que no sea de la API.
    if settings.static_dir is not None:
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app(load_settings())
