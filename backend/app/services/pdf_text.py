"""Extracción del texto de un PDF, con límites para ficheros problemáticos."""

import io
import os
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context, parent_process
from threading import Thread

import pdfplumber

PDF_SIGNATURE = b"%PDF-"
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PAGES = 5
DEFAULT_TIMEOUT_SECONDS = 15.0


class PdfReadError(Exception):
    """El PDF no se puede leer. El mensaje está escrito para el usuario."""


class ScannedPdfError(PdfReadError):
    """El PDF solo contiene imágenes. Leerlo exigiría OCR."""


class PdfTextReader:
    """Lee cada PDF en un proceso aparte.

    Un PDF dañado puede bloquear la lectura. Un hilo no se puede detener desde
    fuera; un proceso, sí. El proceso se reutiliza entre ficheros.
    """

    def __init__(self, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout_seconds = timeout_seconds
        self._executor = _create_executor()

    def read(self, content: bytes) -> str:
        if len(content) > MAX_FILE_BYTES:
            raise PdfReadError("El fichero supera el límite de 5 MB.")
        if not content.startswith(PDF_SIGNATURE):
            raise PdfReadError("No es un PDF. Las fotos de tickets todavía no se pueden leer.")

        future = self._executor.submit(_extract_pages, content)
        try:
            pages = future.result(timeout=self._timeout_seconds)
        except TimeoutError as error:
            self._restart()
            raise PdfReadError("El PDF tarda demasiado en leerse.") from error
        except BrokenProcessPool as error:
            self._restart()
            raise PdfReadError("El PDF está dañado y no se puede abrir.") from error

        if pages is None:
            raise PdfReadError("El PDF está dañado o protegido y no se puede abrir.")
        if len(pages) > MAX_PAGES:
            raise PdfReadError(f"El PDF tiene más de {MAX_PAGES} páginas: no parece un ticket.")

        text = "\n".join(pages)
        if not text.strip():
            raise ScannedPdfError(
                "Este PDF parece escaneado y todavía no se puede leer. "
                "Sube el ticket digital original."
            )
        return text

    def close(self) -> None:
        self._executor.kill_workers()

    def _restart(self) -> None:
        self._executor.kill_workers()
        self._executor = _create_executor()


def _create_executor() -> ProcessPoolExecutor:
    # «spawn» crea un proceso limpio, sin copiar los hilos del servidor.
    return ProcessPoolExecutor(
        max_workers=1, mp_context=get_context("spawn"), initializer=_end_with_parent
    )


def _end_with_parent() -> None:
    """Termina este proceso si la aplicación acaba de golpe y no llega a cerrarlo.

    Suelto, impediría sustituir la carpeta del programa de Windows al actualizarlo.
    """
    parent = parent_process()

    def wait_for_parent() -> None:
        if parent is not None:
            parent.join()
            os._exit(1)

    Thread(target=wait_for_parent, daemon=True).start()


def _extract_pages(content: bytes) -> list[str] | None:
    """Devuelve el texto de cada página, o None si el PDF no se puede abrir.

    Lee como mucho una página más del límite, suficiente para saber que lo supera.
    """
    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            return [page.extract_text() or "" for page in pdf.pages[: MAX_PAGES + 1]]
    except Exception:
        # pdfplumber y sus dependencias lanzan errores muy variados con ficheros
        # dañados. Todos significan lo mismo para quien sube el PDF.
        return None
