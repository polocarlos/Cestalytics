"""Prueba opcional con los tickets reales de quien desarrolla.

Solo se ejecuta si existe tickets/mercadona, que Git ignora. Compara recuentos y
nunca contenido, para que un fallo no imprima datos personales.
"""

import re
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.services.importer import ReceiptImporter

RECEIPTS_DIR = Path(__file__).parents[3] / "tickets" / "mercadona"
PDF_FILES = sorted(RECEIPTS_DIR.rglob("*.pdf"))
PAYMENT_DATA = re.compile(r"\*{4}|TARJ|\bAUT\b|\bAID\b|N\.C:|\bOP:|TEL[ÉE]F|MASTERCARD|\b9\d{8}\b")

pytestmark = pytest.mark.skipif(not PDF_FILES, reason="No hay tickets reales en este equipo")


def import_all(importer: ReceiptImporter, name_prefix: str) -> Counter[str]:
    results = (importer.import_file(name_prefix + f.name, f.read_bytes()) for f in PDF_FILES)
    return Counter(result.status.value for result in results)


def count_values_with_payment_data(engine: Engine) -> int:
    """Revisa todas las columnas de texto, salvo los nombres y huellas de los ficheros."""
    found = 0
    with engine.connect() as connection:
        for table in ("stores", "receipts", "receipt_lines"):
            for row in connection.execute(text(f"SELECT * FROM {table}")):
                found += sum(isinstance(v, str) and bool(PAYMENT_DATA.search(v)) for v in row)
    return found


def test_all_real_receipts_are_imported_once(client: TestClient, engine: Engine) -> None:
    importer = client.app.state.importer  # type: ignore[attr-defined]

    assert import_all(importer, "") == {"imported": len(PDF_FILES)}
    assert import_all(importer, "renombrado ") == {"duplicate": len(PDF_FILES)}
    assert len(client.get("/api/receipts").json()) == len(PDF_FILES)
    assert count_values_with_payment_data(engine) == 0
