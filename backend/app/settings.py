"""Configuración leída de variables de entorno."""

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATABASE_PATH = "data/cestalytics.db"
DEFAULT_NOMINATIM_URL = "https://nominatim.openstreetmap.org"
DEFAULT_CATALOG_URL = "https://huggingface.co"
# Al preparar una versión se sustituye por su número. Ver Dockerfile y desktop/server.py.
DEVELOPMENT_VERSION = "desarrollo"


def get_version() -> str:
    return os.environ.get("CESTALYTICS_VERSION") or DEVELOPMENT_VERSION


@dataclass(frozen=True)
class Settings:
    """Valores que cambian entre el contenedor y el desarrollo en local."""

    database_path: Path
    # Carpeta con la web compilada. En desarrollo no existe: la sirve Vite.
    static_dir: Path | None
    # Servicio que busca las tiendas en el mapa. Se puede usar una instancia propia.
    nominatim_url: str = DEFAULT_NOMINATIM_URL
    # Servidor que publica el catálogo de Mercadona.
    catalog_url: str = DEFAULT_CATALOG_URL

    @property
    def demo_database_path(self) -> Path:
        """La demo usa otro fichero, junto a la base de datos del usuario."""
        return self.database_path.with_name(f"demo-{self.database_path.name}")


def load_settings() -> Settings:
    static_dir = os.environ.get("CESTALYTICS_STATIC_DIR")
    return Settings(
        database_path=Path(os.environ.get("CESTALYTICS_DATABASE_PATH", DEFAULT_DATABASE_PATH)),
        static_dir=Path(static_dir) if static_dir else None,
        nominatim_url=os.environ.get("CESTALYTICS_NOMINATIM_URL", DEFAULT_NOMINATIM_URL),
        catalog_url=os.environ.get("CESTALYTICS_CATALOG_URL", DEFAULT_CATALOG_URL),
    )
