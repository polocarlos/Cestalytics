"""Exportación y borrado de todos los datos."""

from fastapi import APIRouter, Response, status

from app.api.dependencies import EngineDependency, SessionDependency
from app.services.data_management import delete_all_data, export_csv

router = APIRouter()


@router.get("/export.csv", response_class=Response)
def download_csv(session: SessionDependency) -> Response:
    return Response(
        # «utf-8-sig» añade la marca con la que Excel reconoce los acentos.
        content=export_csv(session).encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="cestalytics.csv"'},
    )


@router.delete("/data", status_code=status.HTTP_204_NO_CONTENT)
def delete_data(engine: EngineDependency) -> None:
    delete_all_data(engine)
