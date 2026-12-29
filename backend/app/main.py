"""Punto de entrada: une la API, la demo y la web compilada."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import demo
from app.api.app import create_api, open_database
from app.api.security import LOCAL_HOSTS, LocalOriginMiddleware
from app.services.catalog_download import CatalogClient
from app.services.geocoding import Geocoder
from app.services.pdf_text import PdfTextReader
from app.settings import Settings, load_settings


def create_app(settings: Settings) -> FastAPI:
    api = create_api("Cestalytics")
    demo_api = create_api("Cestalytics, datos de ejemplo")
    demo_api.include_router(demo.router)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        pdf_reader = PdfTextReader()
        geocoder = Geocoder(settings.nominatim_url)
        catalog_client = CatalogClient(settings.catalog_url)
        open_database(api, settings.database_path, pdf_reader, geocoder, catalog_client)
        open_database(demo_api, settings.demo_database_path, pdf_reader, geocoder, catalog_client)
        yield
        pdf_reader.close()
        api.state.engine.dispose()
        demo_api.state.engine.dispose()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.api = api
    app.add_middleware(LocalOriginMiddleware)
    # Impide que una web externa llegue a la app apuntando su dominio a 127.0.0.1.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL_HOSTS))
    app.mount("/api", api)
    app.mount("/demo-api", demo_api)

    # Va al final porque "/" captura cualquier ruta que no sea de la API.
    if settings.static_dir is not None:
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app(load_settings())
