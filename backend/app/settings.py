"""Configuración leída de variables de entorno."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Rutas que cambian entre el contenedor y el desarrollo en local."""

    # Carpeta con la web compilada. En desarrollo no existe: la sirve Vite.
    static_dir: Path | None


def load_settings() -> Settings:
    static_dir = os.environ.get("CESTALYTICS_STATIC_DIR")
    return Settings(static_dir=Path(static_dir) if static_dir else None)
