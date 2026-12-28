"""Punto de entrada: une la API y la web compilada."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import health
from app.settings import Settings, load_settings

# La app es local y no tiene contraseña. Rechazar otros nombres de host impide
# que una web externa llegue a ella apuntando su dominio a 127.0.0.1.
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(
        title="Cestalytics",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    app.include_router(health.router, prefix="/api")

    # Va al final porque "/" captura cualquier ruta que no sea de la API.
    if settings.static_dir is not None:
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")

    return app


app = create_app(load_settings())
