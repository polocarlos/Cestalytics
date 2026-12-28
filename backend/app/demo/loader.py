"""Carga de la demo en su propia base de datos."""

from datetime import date

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.db.models import LocationSource, Store
from app.demo.generator import DEMO_STORES, generate_receipts
from app.services.data_management import delete_all_data
from app.services.importer import ReceiptImporter


def reload_demo(engine: Engine, importer: ReceiptImporter, today: date) -> None:
    """Borra lo que hubiera en la demo y la crea de nuevo."""
    delete_all_data(engine)
    for index, text in enumerate(generate_receipts(today), start=1):
        importer.import_text(f"ejemplo-{index:03}.pdf", text)
    importer.refresh_products()
    _place_stores(engine)


def _place_stores(engine: Engine) -> None:
    positions = {store.code: (store.lat, store.lon) for store in DEMO_STORES}
    with Session(engine) as session, session.begin():
        for store in session.scalars(select(Store)):
            store.lat, store.lon = positions[store.store_code]
            store.location_source = LocationSource.MANUAL
