"""Nombre corto de la tienda, para los tickets que no traen su dirección."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("stores", sa.Column("name", sa.String(), nullable=True))


def downgrade() -> None:
    raise NotImplementedError("No se puede volver a una versión anterior de la base de datos.")
