"""Ruta que indica si la API está en marcha."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.settings import get_version

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str


@router.get("/health")
def get_health() -> HealthResponse:
    return HealthResponse(status="ok", version=get_version())
