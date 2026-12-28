"""Recursos que las rutas piden a la aplicación."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.services.importer import ReceiptImporter


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


def get_importer(request: Request) -> ReceiptImporter:
    return cast(ReceiptImporter, request.app.state.importer)


SessionDependency = Annotated[Session, Depends(get_session)]
ImporterDependency = Annotated[ReceiptImporter, Depends(get_importer)]
