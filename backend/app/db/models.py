"""Tablas de la base de datos. El significado de cada una está en contrato/04-modelo-datos.md."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import Enum, ForeignKey, MetaData, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.parsers.base import ReceiptKind, Unit, UnitPriceSource


class ReceiptStatus(StrEnum):
    OK = "ok"
    NEEDS_REVIEW = "needs_review"
    ACCEPTED = "accepted"


class LocationSource(StrEnum):
    NOMINATIM = "nominatim"
    MANUAL = "manual"


def _enum_type(enum_class: type[StrEnum]) -> Enum:
    """Guarda el valor del enumerado como texto legible."""
    return Enum(
        enum_class,
        native_enum=False,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


class Base(DeclarativeBase):
    # Nombres fijos para que las migraciones puedan modificar las restricciones.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (UniqueConstraint("chain", "store_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chain: Mapped[str]
    store_code: Mapped[str]
    address: Mapped[str]
    postal_code: Mapped[str]
    city: Mapped[str]
    lat: Mapped[float | None]
    lon: Mapped[float | None]
    location_source: Mapped[LocationSource | None] = mapped_column(_enum_type(LocationSource))
    geocoded_at: Mapped[datetime | None]


class Receipt(Base):
    __tablename__ = "receipts"
    __table_args__ = (UniqueConstraint("store_id", "kind", "receipt_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    kind: Mapped[ReceiptKind] = mapped_column(_enum_type(ReceiptKind))
    receipt_number: Mapped[str]
    refund_of_number: Mapped[str | None]
    purchased_at: Mapped[datetime] = mapped_column(index=True)
    total_cents: Mapped[int]
    status: Mapped[ReceiptStatus] = mapped_column(_enum_type(ReceiptStatus))
    review_reason: Mapped[str | None]
    sanitized_text: Mapped[str]
    parser_name: Mapped[str]
    parser_version: Mapped[str]
    imported_at: Mapped[datetime]

    store: Mapped[Store] = relationship()
    lines: Mapped[list[ReceiptLine]] = relationship(
        cascade="all, delete-orphan", order_by="ReceiptLine.position"
    )
    vat: Mapped[list[ReceiptVat]] = relationship(
        cascade="all, delete-orphan", order_by="ReceiptVat.rate_bp"
    )
    files: Mapped[list[ImportedFile]] = relationship(
        cascade="all, delete-orphan", order_by="ImportedFile.id", back_populates="receipt"
    )


class ReceiptLine(Base):
    __tablename__ = "receipt_lines"
    __table_args__ = (UniqueConstraint("receipt_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("receipts.id", ondelete="CASCADE"))
    position: Mapped[int]
    raw_name: Mapped[str] = mapped_column(index=True)
    quantity_milli: Mapped[int]
    unit: Mapped[Unit] = mapped_column(_enum_type(Unit))
    unit_price_cents: Mapped[int]
    unit_price_source: Mapped[UnitPriceSource] = mapped_column(_enum_type(UnitPriceSource))
    amount_cents: Mapped[int]


class ReceiptVat(Base):
    __tablename__ = "receipt_vat"

    receipt_id: Mapped[int] = mapped_column(
        ForeignKey("receipts.id", ondelete="CASCADE"), primary_key=True
    )
    rate_bp: Mapped[int] = mapped_column(primary_key=True)
    base_cents: Mapped[int]
    tax_cents: Mapped[int]


class ImportedFile(Base):
    __tablename__ = "imported_files"
    __table_args__ = (UniqueConstraint("file_sha256", "file_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(
        ForeignKey("receipts.id", ondelete="CASCADE"), index=True
    )
    file_name: Mapped[str]
    file_sha256: Mapped[str]
    imported_at: Mapped[datetime]

    receipt: Mapped[Receipt] = relationship(back_populates="files")
