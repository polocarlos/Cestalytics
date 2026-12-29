"""Catálogo de Mercadona y su relación con los productos de los tickets."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalog_downloads",
        sa.Column("revision", sa.String(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.Column("downloaded_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("revision", name=op.f("pk_catalog_downloads")),
    )
    op.create_table(
        "catalog_products",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("section", sa.String(), nullable=False),
        sa.Column("packaging", sa.String(), nullable=True),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("reference_price_cents", sa.Integer(), nullable=True),
        sa.Column("reference_unit", sa.String(), nullable=True),
        sa.Column("size_milli", sa.Integer(), nullable=True),
        sa.Column("size_unit", sa.String(), nullable=True),
        sa.Column("pack_count", sa.Integer(), nullable=True),
        sa.Column("vat_rate_bp", sa.Integer(), nullable=True),
        sa.Column("is_approximate", sa.Boolean(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalog_products")),
    )
    op.create_table(
        "catalog_matches",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("catalog_id", sa.String(), nullable=True),
        sa.Column(
            "source",
            sa.Enum("rule", "manual", name="valuesource", native_enum=False, length=20),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_catalog_matches_product_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_id"], ["catalog_products.id"], name=op.f("fk_catalog_matches_catalog_id")
        ),
        sa.PrimaryKeyConstraint("product_id", name=op.f("pk_catalog_matches")),
    )
    op.create_index(op.f("ix_catalog_matches_catalog_id"), "catalog_matches", ["catalog_id"])
    op.create_table(
        "catalog_candidates",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("catalog_id", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_catalog_candidates_product_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["catalog_id"], ["catalog_products.id"], name=op.f("fk_catalog_candidates_catalog_id")
        ),
        sa.PrimaryKeyConstraint("product_id", "position", name=op.f("pk_catalog_candidates")),
    )
    op.create_index(op.f("ix_catalog_candidates_catalog_id"), "catalog_candidates", ["catalog_id"])


def downgrade() -> None:
    raise NotImplementedError("No se puede volver a una versión anterior de la base de datos.")
