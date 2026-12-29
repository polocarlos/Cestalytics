from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.db.database import MIGRATIONS_DIR, apply_migrations, create_database_engine
from app.db.models import Base
from app.main import create_app
from app.settings import Settings


def test_migrations_match_the_models(engine: Engine) -> None:
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert differences == []


def test_migrations_can_be_applied_twice(engine: Engine) -> None:
    apply_migrations(engine)


def test_receipts_from_the_first_version_are_kept(tmp_path: Path) -> None:
    database_path = tmp_path / "old.db"
    _create_first_version(database_path)

    app = create_app(Settings(database_path=database_path, static_dir=None))
    with TestClient(app, base_url="http://localhost") as client:
        receipt = client.get("/api/receipts/1").json()
        products = client.get("/api/products").json()

    assert [line["raw_name"] for line in receipt["lines"]] == ["PAN VIEJO", "PAN VIEJO", "LECHE"]
    assert receipt["lines"][0]["vat_rate_bp"] == 400
    assert [product["display_name"] for product in products] == ["Pan viejo", "Leche"]
    assert all(product["category_id"] is not None for product in products)


def test_a_backup_from_the_first_version_can_be_restored(tmp_path: Path) -> None:
    old_path = tmp_path / "old.db"
    _create_first_version(old_path)
    app = create_app(Settings(database_path=tmp_path / "new.db", static_dir=None))
    with TestClient(app, base_url="http://localhost") as client:
        response = client.post("/api/backup", files={"file": ("old.db", old_path.read_bytes())})
        assert response.status_code == 204
        assert len(client.get("/api/products").json()) == 2


def _create_first_version(database_path: Path) -> None:
    """Crea una base de datos como la de la fase 1, con un ticket."""
    engine = create_database_engine(database_path)
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
        connection.execute(
            text(
                "INSERT INTO stores (id, chain, store_code, address, postal_code, city) "
                "VALUES (1, 'mercadona', '9999', 'C/ INVENTADA', '46999', 'VILLAEJEMPLO')"
            )
        )
        connection.execute(
            text(
                "INSERT INTO receipts (id, store_id, kind, receipt_number, purchased_at, "
                "total_cents, status, sanitized_text, parser_name, parser_version, imported_at) "
                "VALUES (1, 1, 'purchase', '9999-1', '2026-01-01 12:00:00', 312, 'ok', '', "
                "'mercadona', '1', '2026-01-02 12:00:00')"
            )
        )
        connection.execute(text("INSERT INTO receipt_vat VALUES (1, 400, 300, 12)"))
        for position, (name, amount) in enumerate(
            [("PAN VIEJO", 110), ("PAN VIEJO", 110), ("LECHE", 92)], start=1
        ):
            connection.execute(
                text(
                    "INSERT INTO receipt_lines (receipt_id, position, raw_name, quantity_milli, "
                    "unit, unit_price_cents, unit_price_source, amount_cents) "
                    "VALUES (1, :position, :name, 1000, 'unit', :amount, 'computed', :amount)"
                ),
                {"position": position, "name": name, "amount": amount},
            )
    engine.dispose()
