"""Recursos que las rutas piden a la aplicación."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.services.geocoding import Geocoder
from app.services.importer import ReceiptImporter


def get_engine(request: Request) -> Engine:
    return cast(Engine, request.app.state.engine)


EngineDependency = Annotated[Engine, Depends(get_engine)]


def get_session(engine: EngineDependency) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def get_importer(request: Request) -> ReceiptImporter:
    return cast(ReceiptImporter, request.app.state.importer)


SessionDependency = Annotated[Session, Depends(get_session)]
ImporterDependency = Annotated[ReceiptImporter, Depends(get_importer)]


def get_geocoder(request: Request) -> Geocoder:
    return cast(Geocoder, request.app.state.geocoder)


GeocoderDependency = Annotated[Geocoder, Depends(get_geocoder)]
