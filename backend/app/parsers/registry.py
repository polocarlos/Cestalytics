"""Supermercados admitidos.

Para añadir uno, crea su parser y agrégalo a SUPERMARKETS. La guía completa está en
docs/nuevo-supermercado.md.
"""

from dataclasses import dataclass

from app.parsers.base import ReceiptParser
from app.parsers.consum import ConsumParser
from app.parsers.mercadona import MercadonaParser


@dataclass(frozen=True)
class Supermarket:
    # Nombre para mostrar.
    name: str
    parser: ReceiptParser
    # Tiene un catálogo de productos que se puede descargar.
    has_catalog: bool = False

    @property
    def key(self) -> str:
        """Identificador que se guarda en la columna «chain» de la base de datos."""
        return self.parser.name


SUPERMARKETS: tuple[Supermarket, ...] = (
    Supermarket("Mercadona", MercadonaParser(), has_catalog=True),
    Supermarket("Consum", ConsumParser()),
)
CHAINS_WITH_CATALOG = {market.key for market in SUPERMARKETS if market.has_catalog}


def find_parser(text: str) -> ReceiptParser | None:
    return next((market.parser for market in SUPERMARKETS if market.parser.matches(text)), None)


def get_supermarket_name(chain: str) -> str:
    return next((market.name for market in SUPERMARKETS if market.key == chain), chain)
