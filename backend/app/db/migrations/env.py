"""Configuración de Alembic.

La aplicación le pasa su conexión. Desde la línea de órdenes, abre la suya.
"""

from alembic import context
from sqlalchemy import Connection

from app.db.database import create_database_engine
from app.db.models import Base
from app.settings import load_settings


def run_migrations(connection: Connection) -> None:
    # SQLite apenas permite modificar tablas: el modo «batch» las recrea.
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


provided_connection = context.config.attributes.get("connection")
if provided_connection is not None:
    run_migrations(provided_connection)
else:
    with create_database_engine(load_settings().database_path).begin() as own_connection:
        run_migrations(own_connection)
