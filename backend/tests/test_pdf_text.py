from collections.abc import Iterator

import pytest

from app.services.pdf_text import MAX_FILE_BYTES, PdfReadError, PdfTextReader, ScannedPdfError
from tests.sample_receipts import CLASSIC_RECEIPT, make_pdf, make_scanned_pdf


@pytest.fixture(scope="module")
def reader() -> Iterator[PdfTextReader]:
    pdf_reader = PdfTextReader()
    yield pdf_reader
    pdf_reader.close()


def test_reads_the_text(reader: PdfTextReader) -> None:
    assert "FACTURA SIMPLIFICADA: 9999-020-100001" in reader.read(make_pdf(CLASSIC_RECEIPT))


def test_pdf_without_text_is_reported_as_scanned(reader: PdfTextReader) -> None:
    with pytest.raises(ScannedPdfError):
        reader.read(make_scanned_pdf())


@pytest.mark.parametrize(
    ("content", "expected_message"),
    [
        (b"", "No es un PDF"),
        (b"\xff\xd8\xff una foto", "No es un PDF"),
        (b"%PDF-1.7 contenido roto", "está dañado"),
        (b"%PDF-" + b"0" * MAX_FILE_BYTES, "supera el límite"),
    ],
)
def test_invalid_files_are_explained(
    reader: PdfTextReader, content: bytes, expected_message: str
) -> None:
    with pytest.raises(PdfReadError, match=expected_message):
        reader.read(content)


def test_reader_recovers_after_a_timeout() -> None:
    reader = PdfTextReader(timeout_seconds=0)
    try:
        with pytest.raises(PdfReadError, match="tarda demasiado"):
            reader.read(make_pdf(CLASSIC_RECEIPT))

        reader._timeout_seconds = 15
        assert "MERCADONA" in reader.read(make_pdf(CLASSIC_RECEIPT))
    finally:
        reader.close()
