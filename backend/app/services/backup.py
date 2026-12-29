"""Copia de seguridad: guardar la base de datos en un fichero y recuperarla.

Una copia puede venir de una versión anterior, estar dañada o no ser siquiera una
base de datos. Por eso se comprueba y se actualiza aparte, y solo entonces
sustituye a la actual.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic.util.exc import CommandError
from sqlalchemy import Engine
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session

from app.db.database import apply_migrations, create_database_engine
from app.db.models import Base
from app.services.products import refresh_derived_data, sync_categories

MAX_BACKUP_BYTES = 200 * 1024 * 1024
EXPECTED_TABLES = {*Base.metadata.tables, "alembic_version"}


class BackupError(Exception):
    """La copia no se puede usar. El mensaje está escrito para el usuario."""


def create_backup(engine: Engine) -> bytes:
    """Devuelve una copia coherente aunque la aplicación se esté usando."""
    with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        backup_path = Path(folder) / "copia.db"
        with _connect(engine) as source, closing(sqlite3.connect(backup_path)) as target:
            source.backup(target)
        return backup_path.read_bytes()


def restore_backup(engine: Engine, content: bytes) -> None:
    """Sustituye todos los datos por los de la copia, o lanza BackupError sin cambiar nada."""
    with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        backup_path = Path(folder) / "copia.db"
        backup_path.write_bytes(content)
        _check_file(backup_path)
        _update_to_current_version(backup_path)
        with closing(sqlite3.connect(backup_path)) as source, _connect(engine) as target:
            source.backup(target)


@contextmanager
def _connect(engine: Engine) -> Iterator[sqlite3.Connection]:
    """Da acceso a la conexión de SQLite, que es la que sabe copiar bases de datos."""
    connection = engine.raw_connection()
    try:
        yield connection.driver_connection  # type: ignore[misc]
    finally:
        connection.close()


def _check_file(path: Path) -> None:
    try:
        with closing(sqlite3.connect(path)) as connection:
            [integrity] = connection.execute("PRAGMA integrity_check(1)").fetchone()
            objects = connection.execute("SELECT type, name FROM sqlite_master").fetchall()
    except sqlite3.DatabaseError as error:
        raise BackupError("Este fichero no es una copia de Cestalytics.") from error

    if integrity != "ok":
        raise BackupError("La copia está dañada y no se puede recuperar.")
    tables = {name for kind, name in objects if kind == "table"}
    # Cestalytics no usa disparadores ni vistas: un fichero ajeno podría traerlos
    # para ejecutar órdenes.
    has_code = any(kind in ("trigger", "view") for kind, _ in objects)
    if "alembic_version" not in tables or has_code:
        raise BackupError("Este fichero no es una copia de Cestalytics.")


def _update_to_current_version(path: Path) -> None:
    engine = create_database_engine(path)
    try:
        apply_migrations(engine)
        with engine.connect() as connection:
            tables = set(engine.dialect.get_table_names(connection))
        if tables != EXPECTED_TABLES:
            raise BackupError("Este fichero no es una copia de Cestalytics.")
        with Session(engine) as session, session.begin():
            sync_categories(session)
            refresh_derived_data(session)
    except CommandError as error:
        # Alembic no conoce la versión de la copia.
        raise BackupError(
            "La copia es de una versión más nueva de Cestalytics. Actualiza la aplicación antes."
        ) from error
    except (DatabaseError, LookupError) as error:
        raise BackupError("La copia está dañada y no se puede recuperar.") from error
    finally:
        engine.dispose()
