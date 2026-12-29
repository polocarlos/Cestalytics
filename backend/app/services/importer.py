"""Importación de tickets: leer, validar, descartar duplicados y guardar."""

import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import PureWindowsPath
from threading import Lock

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    ImportedFile,
    ProductAlias,
    Receipt,
    ReceiptLine,
    ReceiptStatus,
    ReceiptVat,
    Store,
)
from app.parsers.base import ParsedReceipt, ParsedStore, ReceiptFormatError, ReceiptParser
from app.parsers.registry import SUPERMARKETS, find_parser
from app.services.pdf_text import PdfReadError, PdfTextReader, ScannedPdfError
from app.services.products import find_or_create_aliases, refresh_derived_data

logger = logging.getLogger(__name__)

MAX_FILE_NAME_LENGTH = 255


class ImportStatus(StrEnum):
    IMPORTED = "imported"
    NEEDS_REVIEW = "needs_review"
    DUPLICATE = "duplicate"
    SCANNED = "scanned"
    NOT_RECOGNIZED = "not_recognized"
    ERROR = "error"


@dataclass(frozen=True)
class ImportedReceipt:
    """Lo justo para reconocer el ticket sin abrirlo."""

    id: int
    chain: str
    purchased_at: datetime
    line_count: int
    total_cents: int


@dataclass(frozen=True)
class ImportResult:
    file_name: str
    status: ImportStatus
    message: str
    # Nulo si el fichero no contiene un ticket que se pueda leer.
    receipt: ImportedReceipt | None = None
    # Solo para mostrarlas al subir el fichero: no se guardan.
    unrecognized_lines: tuple[str, ...] = ()


class ReceiptImporter:
    def __init__(self, engine: Engine, pdf_reader: PdfTextReader) -> None:
        self._engine = engine
        self._pdf_reader = pdf_reader
        # Dos subidas simultáneas del mismo ticket deben verse la una a la otra.
        self._lock = Lock()

    def import_file(self, original_name: str, content: bytes) -> ImportResult:
        """Importa un PDF. Los problemas se devuelven como resultado, no como excepción."""
        file_name = _clean_file_name(original_name)
        with self._lock:
            try:
                return self._import(file_name, content)
            except ScannedPdfError as error:
                return ImportResult(file_name, ImportStatus.SCANNED, str(error))
            except PdfReadError as error:
                return ImportResult(file_name, ImportStatus.ERROR, str(error))
            except ReceiptFormatError as error:
                message = f"Es un ticket admitido, pero no se entiende su formato. {error}."
                return ImportResult(file_name, ImportStatus.ERROR, message)
            except Exception as error:
                # Un fichero inesperado no debe detener a los demás. El registro
                # solo incluye el tipo de error: el texto podría contener datos.
                logger.error("Error inesperado al importar: %s", type(error).__name__)
                message = "Ha ocurrido un error inesperado al leer este fichero."
                return ImportResult(file_name, ImportStatus.ERROR, message)

    def import_text(self, file_name: str, text: str) -> ImportResult:
        """Importa un ticket del que ya se tiene el texto. Lo usa la demo."""
        file_sha256 = hashlib.sha256(text.encode()).hexdigest()
        with self._lock, Session(self._engine) as session, session.begin():
            return _save_receipt(session, file_name, file_sha256, text)

    def refresh_products(self) -> None:
        """Recalcula los productos. Se llama una vez por subida, no por fichero."""
        with self._lock, Session(self._engine) as session, session.begin():
            refresh_derived_data(session)

    def _import(self, file_name: str, content: bytes) -> ImportResult:
        file_sha256 = hashlib.sha256(content).hexdigest()
        with Session(self._engine) as session, session.begin():
            known_receipt = _find_by_hash(session, file_sha256)
            if known_receipt is not None:
                return _register_duplicate(known_receipt, file_name, file_sha256)
            text = self._pdf_reader.read(content)
            return _save_receipt(session, file_name, file_sha256, text)


def _save_receipt(session: Session, file_name: str, file_sha256: str, text: str) -> ImportResult:
    parser = find_parser(text)
    if parser is None:
        names = " o ".join(market.name for market in SUPERMARKETS)
        message = f"No parece un ticket digital de {names}."
        return ImportResult(file_name, ImportStatus.NOT_RECOGNIZED, message)

    parsed = parser.parse(text)
    store = _find_or_create_store(session, parsed.store)
    known_receipt = _find_by_number(session, store, parsed)
    if known_receipt is not None:
        return _register_duplicate(known_receipt, file_name, file_sha256)

    _refresh_address(session, store, parsed)
    raw_names = {line.raw_name for line in parsed.lines}
    aliases = find_or_create_aliases(session, store.chain, raw_names)
    receipt = _build_receipt(parsed, parser, store, aliases)
    receipt.files.append(
        ImportedFile(file_name=file_name, file_sha256=file_sha256, imported_at=receipt.imported_at)
    )
    session.add(receipt)
    session.flush()
    return _describe_import(file_name, receipt, parsed)


def _summarize(receipt: Receipt) -> ImportedReceipt:
    return ImportedReceipt(
        id=receipt.id,
        chain=receipt.store.chain,
        purchased_at=receipt.purchased_at,
        line_count=len(receipt.lines),
        total_cents=receipt.total_cents,
    )


def _clean_file_name(original_name: str) -> str:
    # PureWindowsPath entiende tanto «\» como «/».
    name = PureWindowsPath(original_name).name or "sin nombre"
    return name[:MAX_FILE_NAME_LENGTH]


def _find_by_hash(session: Session, file_sha256: str) -> Receipt | None:
    query = select(Receipt).join(Receipt.files).where(ImportedFile.file_sha256 == file_sha256)
    return session.scalars(query.limit(1)).first()


def _find_by_number(session: Session, store: Store, parsed: ParsedReceipt) -> Receipt | None:
    query = select(Receipt).where(
        Receipt.store_id == store.id,
        Receipt.kind == parsed.kind,
        Receipt.receipt_number == parsed.receipt_number,
    )
    return session.scalars(query).first()


def _register_duplicate(receipt: Receipt, file_name: str, file_sha256: str) -> ImportResult:
    first_file = receipt.files[0]
    message = f"Ya lo agregaste el {first_file.imported_at:%d/%m/%Y} como «{first_file.file_name}»."

    known_files = {(file.file_sha256, file.file_name) for file in receipt.files}
    if (file_sha256, file_name) not in known_files:
        receipt.files.append(
            ImportedFile(file_name=file_name, file_sha256=file_sha256, imported_at=datetime.now())
        )
    return ImportResult(file_name, ImportStatus.DUPLICATE, message, _summarize(receipt))


def _find_or_create_store(session: Session, parsed: ParsedStore) -> Store:
    query = select(Store).where(Store.chain == parsed.chain, Store.store_code == parsed.store_code)
    store = session.scalars(query).first()
    if store is None:
        store = Store(
            chain=parsed.chain,
            store_code=parsed.store_code,
            name=parsed.name,
            address=parsed.address,
            postal_code=parsed.postal_code,
            city=parsed.city,
        )
        session.add(store)
        session.flush()
    return store


def _refresh_address(session: Session, store: Store, parsed: ParsedReceipt) -> None:
    """Conserva la dirección del ticket más reciente, aunque se suban desordenados."""
    query = select(func.max(Receipt.purchased_at)).where(Receipt.store_id == store.id)
    latest_purchase = session.scalar(query)
    if latest_purchase is None or parsed.purchased_at >= latest_purchase:
        store.name = parsed.store.name
        store.address = parsed.store.address
        store.postal_code = parsed.store.postal_code
        store.city = parsed.store.city


def _build_receipt(
    parsed: ParsedReceipt,
    parser: ReceiptParser,
    store: Store,
    aliases: dict[str, ProductAlias],
) -> Receipt:
    review_reason = _find_review_reason(parsed)
    return Receipt(
        store=store,
        kind=parsed.kind,
        receipt_number=parsed.receipt_number,
        refund_of_number=parsed.refund_of_number,
        purchased_at=parsed.purchased_at,
        total_cents=parsed.total_cents,
        status=ReceiptStatus.OK if review_reason is None else ReceiptStatus.NEEDS_REVIEW,
        review_reason=review_reason,
        sanitized_text=parsed.sanitized_text,
        parser_name=parser.name,
        parser_version=parser.version,
        imported_at=datetime.now(),
        lines=[
            ReceiptLine(
                position=position,
                alias=aliases[line.raw_name],
                quantity_milli=line.quantity_milli,
                unit=line.unit,
                unit_price_cents=line.unit_price_cents,
                unit_price_source=line.unit_price_source,
                amount_cents=line.amount_cents,
            )
            for position, line in enumerate(parsed.lines, start=1)
        ],
        vat=[
            ReceiptVat(rate_bp=vat.rate_bp, base_cents=vat.base_cents, tax_cents=vat.tax_cents)
            for vat in parsed.vat
        ],
    )


def _find_review_reason(parsed: ParsedReceipt) -> str | None:
    reasons = []
    if parsed.unrecognized_lines:
        reasons.append(f"Líneas de producto sin reconocer: {len(parsed.unrecognized_lines)}.")
    if not parsed.lines_match_total:
        reasons.append("Los productos no suman el total.")
    if not parsed.vat_matches_total:
        reasons.append("El desglose de IVA no suma el total.")
    return " ".join(reasons) or None


def _describe_import(file_name: str, receipt: Receipt, parsed: ParsedReceipt) -> ImportResult:
    if receipt.review_reason is None:
        return ImportResult(
            file_name, ImportStatus.IMPORTED, "Ticket importado.", _summarize(receipt)
        )
    return ImportResult(
        file_name,
        ImportStatus.NEEDS_REVIEW,
        f"Importado, pero hay que revisarlo. {receipt.review_reason}",
        _summarize(receipt),
        parsed.unrecognized_lines,
    )
