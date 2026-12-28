"""Productos, categorías e IVA por línea.

Los nombres impresos pasan de receipt_lines a product_aliases. Los tickets ya
importados se conservan: se crea un producto por cada nombre distinto.
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("group_name", sa.String(), nullable=False),
        sa.Column("is_essential", sa.Boolean(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categories")),
        sa.UniqueConstraint("key", name=op.f("uq_categories_key")),
    )
    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chain", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column(
            "category_source",
            sa.Enum("rule", "manual", name="valuesource", native_enum=False, length=20),
            nullable=False,
        ),
        sa.Column("variable_weight", sa.Boolean(), nullable=False),
        sa.Column(
            "variable_weight_source",
            sa.Enum("rule", "manual", name="valuesource", native_enum=False, length=20),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["categories.id"], name=op.f("fk_products_category_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_products")),
    )
    with op.batch_alter_table("products", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_products_category_id"), ["category_id"], unique=False)

    op.create_table(
        "product_aliases",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chain", sa.String(), nullable=False),
        sa.Column("raw_name", sa.String(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["product_id"], ["products.id"], name=op.f("fk_product_aliases_product_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product_aliases")),
        sa.UniqueConstraint("chain", "raw_name", name=op.f("uq_product_aliases_chain")),
    )
    with op.batch_alter_table("product_aliases", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_product_aliases_product_id"), ["product_id"], unique=False
        )

    with op.batch_alter_table("receipt_lines", schema=None) as batch_op:
        batch_op.add_column(sa.Column("alias_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("vat_rate_bp", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "vat_source",
                sa.Enum("proven", "inferred", name="vatsource", native_enum=False, length=20),
                nullable=True,
            )
        )

    _create_products_from_lines()

    with op.batch_alter_table("receipt_lines", schema=None) as batch_op:
        batch_op.alter_column("alias_id", existing_type=sa.Integer(), nullable=False)
        batch_op.drop_index(batch_op.f("ix_receipt_lines_raw_name"))
        batch_op.create_index(batch_op.f("ix_receipt_lines_alias_id"), ["alias_id"], unique=False)
        batch_op.create_foreign_key(
            batch_op.f("fk_receipt_lines_alias_id"), "product_aliases", ["alias_id"], ["id"]
        )
        batch_op.drop_column("raw_name")


def _create_products_from_lines() -> None:
    connection = op.get_bind()
    names = connection.execute(
        sa.text(
            "SELECT DISTINCT stores.chain, receipt_lines.raw_name FROM receipt_lines "
            "JOIN receipts ON receipts.id = receipt_lines.receipt_id "
            "JOIN stores ON stores.id = receipts.store_id"
        )
    ).all()
    for chain, raw_name in names:
        # La categoría y el resto de datos se calculan al arrancar la aplicación.
        product_id = connection.execute(
            sa.text(
                "INSERT INTO products (chain, display_name, category_source, variable_weight, "
                "variable_weight_source) VALUES (:chain, :display_name, 'rule', 0, 'rule') "
                "RETURNING id"
            ),
            {"chain": chain, "display_name": raw_name.capitalize()},
        ).scalar_one()
        connection.execute(
            sa.text(
                "INSERT INTO product_aliases (chain, raw_name, product_id) "
                "VALUES (:chain, :raw_name, :product_id)"
            ),
            {"chain": chain, "raw_name": raw_name, "product_id": product_id},
        )
    connection.execute(
        sa.text(
            "UPDATE receipt_lines SET alias_id = (SELECT product_aliases.id FROM product_aliases "
            "JOIN receipts ON receipts.id = receipt_lines.receipt_id "
            "JOIN stores ON stores.id = receipts.store_id "
            "WHERE product_aliases.chain = stores.chain "
            "AND product_aliases.raw_name = receipt_lines.raw_name)"
        )
    )


def downgrade() -> None:
    raise NotImplementedError("No se puede volver a una versión anterior de la base de datos.")
