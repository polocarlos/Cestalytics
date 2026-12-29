"""Subida de tickets."""

from fastapi import APIRouter, UploadFile
from pydantic import BaseModel

from app.api.dependencies import ImporterDependency
from app.services.importer import ImportedReceipt, ImportStatus
from app.services.pdf_text import MAX_FILE_BYTES

router = APIRouter()


class ImportResponse(BaseModel):
    file_name: str
    status: ImportStatus
    message: str
    # Nulo si el fichero no contiene un ticket que se pueda leer.
    receipt: ImportedReceipt | None
    unrecognized_lines: list[str]


@router.post("/imports")
def import_receipts(files: list[UploadFile], importer: ImporterDependency) -> list[ImportResponse]:
    """Importa uno o varios PDF y devuelve el resultado de cada uno, en el mismo orden."""
    responses = []
    for file in files:
        # Un byte más del límite basta para saber que lo supera.
        content = file.file.read(MAX_FILE_BYTES + 1)
        result = importer.import_file(file.filename or "", content)
        responses.append(
            ImportResponse(
                file_name=result.file_name,
                status=result.status,
                message=result.message,
                receipt=result.receipt,
                unrecognized_lines=list(result.unrecognized_lines),
            )
        )
    importer.refresh_products()
    return responses
