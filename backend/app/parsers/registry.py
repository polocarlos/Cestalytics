"""Lista de supermercados admitidos.

Para añadir uno, crea su parser y agrégalo a PARSERS.
"""

from app.parsers.base import ReceiptParser
from app.parsers.mercadona import MercadonaParser

PARSERS: tuple[ReceiptParser, ...] = (MercadonaParser(),)


def find_parser(text: str) -> ReceiptParser | None:
    for parser in PARSERS:
        if parser.matches(text):
            return parser
    return None
