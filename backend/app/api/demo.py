"""Preparación de los datos inventados. Esta ruta solo existe en la API de la demo."""

from datetime import date

from fastapi import APIRouter, status

from app.api.dependencies import EngineDependency, ImporterDependency
from app.demo.loader import reload_demo

router = APIRouter()


@router.post("/reload", status_code=status.HTTP_204_NO_CONTENT)
def reload(engine: EngineDependency, importer: ImporterDependency) -> None:
    """Deja la demo como al principio."""
    reload_demo(engine, importer, date.today())
