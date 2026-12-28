"""Lectura del catálogo de categorías y elección de la categoría de un producto."""

import re
import tomllib
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

CATALOG_PATH = Path(__file__).with_name("catalog.toml")


@dataclass(frozen=True)
class CatalogCategory:
    key: str
    name: str
    group: str
    essential: bool
    # Cada clave es una lista de palabras: «tomate frito» es ("tomate", "frito").
    keywords: tuple[tuple[str, ...], ...]


@cache
def load_catalog() -> tuple[CatalogCategory, ...]:
    data = tomllib.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return tuple(
        CatalogCategory(
            key=category["key"],
            name=category["name"],
            group=category["group"],
            essential=category["essential"],
            keywords=tuple(tuple(keyword.split()) for keyword in category["keywords"]),
        )
        for category in data["categories"]
    )


def split_words(name: str) -> list[str]:
    """Convierte «Q.RALLADO S/LACT Piña» en ["q", "rallado", "s", "lact", "pina"]."""
    decomposed = unicodedata.normalize("NFD", name.lower())
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.findall(r"[a-z0-9]+", without_accents)


@cache
def find_category_key(raw_name: str) -> str | None:
    """Devuelve la categoría del producto, o None si ninguna regla lo reconoce."""
    words = split_words(raw_name)
    best_key: str | None = None
    best_length = 0

    for category in load_catalog():
        for keyword in category.keywords:
            # Exigir más palabras, y no las mismas, da prioridad a la primera categoría.
            if len(keyword) > best_length and _appears_in_order(keyword, words):
                best_key = category.key
                best_length = len(keyword)
    return best_key


def _appears_in_order(keyword: tuple[str, ...], words: list[str]) -> bool:
    remaining_words = iter(words)
    return all(
        any(_word_matches(expected, word) for word in remaining_words) for expected in keyword
    )


def _word_matches(expected: str, word: str) -> bool:
    if expected.endswith("*"):
        return word.startswith(expected[:-1])
    return word == expected
