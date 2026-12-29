"""Prueba opcional con los tickets reales de quien desarrolla.

Solo se ejecuta si hay PDF en tickets/, que Git ignora. Compara recuentos y
nunca contenido, para que un fallo no imprima datos personales.
"""

import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.main import create_app
from app.services.importer import ReceiptImporter
from app.settings import Settings

RECEIPTS_DIR = Path(__file__).parents[3] / "tickets"
PDF_FILES = sorted(RECEIPTS_DIR.rglob("*.pdf"))
PERSONAL_DATA = re.compile(
    r"\*{4}|TARJ|\bAUT|\bAID\b|N\.C:|\bOP:|TEL[ÉE]F|TLF|MASTERCARD|\b9\d{8}\b"
    # Consum: DNI o número de socio, y quién atendió.
    r"|SOCIO|\bDNI\b|\b\d{8}[A-Z]\b|ATENDIDO",
    re.IGNORECASE,
)

pytestmark = pytest.mark.skipif(not PDF_FILES, reason="No hay tickets reales en este equipo")


def import_all(importer: ReceiptImporter, name_prefix: str) -> Counter[str]:
    results = (importer.import_file(name_prefix + f.name, f.read_bytes()) for f in PDF_FILES)
    return Counter(result.status.value for result in results)


def count_values_with_personal_data(engine: Engine) -> int:
    """Revisa todas las columnas de texto, salvo los nombres y huellas de los ficheros."""
    found = 0
    with engine.connect() as connection:
        for table in ("stores", "receipts", "receipt_lines"):
            for row in connection.execute(text(f"SELECT * FROM {table}")):
                found += sum(isinstance(v, str) and bool(PERSONAL_DATA.search(v)) for v in row)
    return found


@pytest.fixture(scope="module")
def real_client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    """La aplicación con todos los tickets ya importados. Se comparte porque tarda."""
    database_path = tmp_path_factory.mktemp("real") / "test.db"
    app = create_app(Settings(database_path=database_path, static_dir=None))
    with TestClient(app, base_url="http://localhost") as client:
        assert import_all(app.state.api.state.importer, "") == {"imported": len(PDF_FILES)}
        app.state.api.state.importer.refresh_products()
        yield client


@pytest.fixture(scope="module")
def real_engine(real_client: TestClient) -> Engine:
    engine = real_client.app.state.api.state.engine  # type: ignore[attr-defined]
    assert isinstance(engine, Engine)
    return engine


def test_renamed_files_are_duplicates(real_client: TestClient) -> None:
    importer = real_client.app.state.api.state.importer  # type: ignore[attr-defined]

    assert import_all(importer, "renombrado ") == {"duplicate": len(PDF_FILES)}
    assert len(real_client.get("/api/receipts").json()) == len(PDF_FILES)


def test_personal_data_is_not_stored(real_engine: Engine) -> None:
    assert count_values_with_personal_data(real_engine) == 0


def test_most_spending_is_classified(real_client: TestClient) -> None:
    products = real_client.get("/api/products").json()
    spent = sum(product["spent_cents"] for product in products)
    classified = sum(p["spent_cents"] for p in products if p["category_id"] is not None)

    assert classified / spent > 0.85


def test_vat_by_line_agrees_with_the_receipts(real_engine: Engine) -> None:
    with real_engine.connect() as connection:
        lines = connection.scalar(text("SELECT count(*) FROM receipt_lines")) or 0
        with_vat = connection.scalar(text("SELECT count(vat_rate_bp) FROM receipt_lines")) or 0
        # En los tickets con todas las líneas resueltas, cada tipo debe sumar lo impreso.
        mismatches = connection.scalar(
            text(
                "SELECT count(*) FROM receipt_vat AS vat "
                "WHERE NOT EXISTS (SELECT 1 FROM receipt_lines AS line "
                "  WHERE line.receipt_id = vat.receipt_id AND line.vat_rate_bp IS NULL) "
                "AND vat.base_cents + vat.tax_cents != (SELECT coalesce(sum(line.amount_cents), 0) "
                "  FROM receipt_lines AS line "
                "  WHERE line.receipt_id = vat.receipt_id AND line.vat_rate_bp = vat.rate_bp)"
            )
        )

    assert with_vat / lines > 0.80
    assert mismatches == 0
