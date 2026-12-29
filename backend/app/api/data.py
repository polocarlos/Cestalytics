"""Exportación, copia de seguridad y borrado de todos los datos."""

from datetime import date

from fastapi import APIRouter, HTTPException, Response, UploadFile, status

from app.api.dependencies import EngineDependency, SessionDependency
from app.services.backup import MAX_BACKUP_BYTES, BackupError, create_backup, restore_backup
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


@router.get("/backup", response_class=Response)
def download_backup(engine: EngineDependency) -> Response:
    file_name = f"cestalytics-{date.today()}.db"
    return Response(
        content=create_backup(engine),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.post("/backup", status_code=status.HTTP_204_NO_CONTENT)
def upload_backup(file: UploadFile, engine: EngineDependency) -> None:
    """Sustituye todos los datos por los de la copia."""
    content = file.file.read(MAX_BACKUP_BYTES + 1)
    if len(content) > MAX_BACKUP_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La copia es demasiado grande.")
    try:
        restore_backup(engine, content)
    except BackupError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error


@router.delete("/data", status_code=status.HTTP_204_NO_CONTENT)
def delete_data(engine: EngineDependency) -> None:
    delete_all_data(engine)
