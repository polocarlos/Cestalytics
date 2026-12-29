"""Emparejamiento de los productos de los tickets con el catálogo.

El ticket abrevia los nombres («Q. UNTAR SUAVE») y no lleva código de barras. Se
puntúa cada candidato con tres señales: las palabras, el precio y la sección.
Solo se acepta sin preguntar si destaca claramente sobre los demás.
"""

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from app.categorization.catalog import split_words

MAX_CANDIDATES = 3
MIN_COVERAGE = 0.6
MIN_SCORE = 0.45
# Condiciones para aceptar una pareja sin preguntar.
CLEAR_COVERAGE = 0.8
CLEAR_MARGIN = 0.08
CLEAR_PRICE_RATIOS = (0.75, 1.35)
# Parte del nombre del catálogo que puede faltar en el ticket si el precio cambia.
CLEAR_MAX_UNEXPLAINED = 0.6

STOP_WORDS = {"de", "con", "la", "el", "y", "en", "al", "a", "del", "los", "las", "para"}
# «S/LACT» y «C/COOKIES»: sin y con.
SHORT_WORDS = {"s", "c", "sin"}
# El ticket no escribe las marcas propias.
OWN_BRANDS = {"hacendado", "deliplus", "bosque", "verde", "compy"}

PACK = re.compile(r"\b(?:PACK|P|X)[ .-]?(\d{1,2})\b|\b(\d{1,2}) ?(?:UN|UD|UDS)\b")
SIZE = re.compile(r"\b(\d+(?:[.,]\d+)?) ?(KG|GR|G|ML|CL|L)\b")
SIZE_IN_BASE_UNIT = {"KG": 1.0, "GR": 0.001, "G": 0.001, "L": 1.0, "CL": 0.01, "ML": 0.001}

# Secciones del catálogo donde puede estar cada categoría de la aplicación.
SECTIONS: Mapping[str, set[str]] = {
    "fruit_vegetables": {"Fruta y verdura"},
    "meat": {"Carne", "Congelados"},
    "fish": {"Marisco y pescado", "Congelados", "Conservas, caldos y cremas"},
    "milk_eggs": {"Huevos, leche y mantequilla"},
    "yogurt_desserts": {"Postres y yogures", "Huevos, leche y mantequilla"},
    "deli": {"Charcutería y quesos"},
    "bread": {"Panadería y pastelería"},
    "pastries": {"Panadería y pastelería", "Cereales y galletas"},
    "legumes_rice_pasta": {"Arroz, legumbres y pasta", "Conservas, caldos y cremas"},
    "oil": {"Aceite, especias y salsas"},
    "pantry": {"Aceite, especias y salsas", "Conservas, caldos y cremas"},
    "breakfast": {"Cacao, café e infusiones", "Cereales y galletas"},
    "preserves": {"Conservas, caldos y cremas", "Aperitivos"},
    "sweets_snacks": {"Azúcar, caramelos y chocolate", "Aperitivos"},
    "nuts": {"Aperitivos"},
    "prepared": {"Pizzas y platos preparados", "Congelados", "Conservas, caldos y cremas"},
    "frozen": {"Congelados"},
    "alcohol": {"Bodega"},
    "drinks": {"Agua y refrescos", "Zumos"},
    "water": {"Agua y refrescos"},
    "hygiene": {"Cuidado facial y corporal", "Limpieza y hogar", "Cuidado del cabello"},
    "personal_care": {
        "Cuidado facial y corporal",
        "Cuidado del cabello",
        "Maquillaje",
        "Fitoterapia y parafarmacia",
    },
    "cleaning_home": {"Limpieza y hogar"},
}


@dataclass(frozen=True)
class CatalogEntry:
    id: str
    name: str
    section: str
    packaging: str | None
    price_cents: int
    # Precio por kilo, si el catálogo lo da.
    kilo_price_cents: int | None
    size_milli: int | None
    pack_count: int | None


@dataclass(frozen=True)
class TicketProduct:
    id: int
    raw_name: str
    category_key: str | None
    last_price_cents: int
    is_per_kilo: bool
    is_tray: bool


@dataclass(frozen=True)
class MatchResult:
    # De mayor a menor puntuación.
    candidate_ids: list[str]
    is_clear: bool


@dataclass(frozen=True)
class _Name:
    words: list[str]
    pack_count: int | None
    size: float | None


@dataclass
class _Score:
    entry: CatalogEntry
    # Parte del nombre del ticket que se encuentra en el catálogo, de 0 a 1.
    coverage: float
    # Parte del nombre del catálogo que el ticket no menciona, de 0 a 1.
    unexplained: float
    price_ratio: float | None
    total: float = field(default=0.0)


class CatalogMatcher:
    """Prepara el catálogo una vez para buscar en él muchos productos."""

    def __init__(self, entries: Iterable[CatalogEntry]) -> None:
        self._entries = list(entries)
        self._names = [_get_words(entry.name) for entry in self._entries]
        self._extras = [_get_words(entry.packaging or "") for entry in self._entries]
        self._frequencies = Counter(word for words in self._names for word in set(words))
        # Los productos que contienen cada palabra, y las palabras por su inicial:
        # una abreviatura siempre conserva la primera letra.
        self._entries_by_word: defaultdict[str, set[int]] = defaultdict(set)
        self._words_by_initial: defaultdict[str, set[str]] = defaultdict(set)
        for index, words in enumerate(self._names):
            for word in (*words, *self._extras[index]):
                self._entries_by_word[word].add(index)
                self._words_by_initial[word[0]].add(word)

    def match(self, product: TicketProduct) -> MatchResult:
        name = _parse_ticket_name(product.raw_name)
        scores = self._score_all(name)
        for score in scores:
            score.price_ratio = _get_price_ratio(product, score.entry)
            score.total = (
                score.coverage
                - 0.22 * score.unexplained
                + _rate_price(product, score.price_ratio)
                + _rate_section(product, score.entry)
                + _rate_format(name, score.entry)
            )
        valid = [
            score for score in scores if score.coverage >= MIN_COVERAGE and score.total >= MIN_SCORE
        ]
        valid.sort(key=lambda score: (-score.total, score.entry.id))
        return MatchResult(
            [score.entry.id for score in valid[:MAX_CANDIDATES]], is_clear=_is_clear(valid)
        )

    def search(self, text: str, limit: int) -> list[str]:
        """Busca por nombre, para elegir a mano."""
        scores = self._score_all(_Name(_get_words(text), None, None))
        scores.sort(key=lambda score: (-score.coverage, score.unexplained, score.entry.id))
        return [score.entry.id for score in scores[:limit] if score.coverage >= MIN_COVERAGE]

    def _score_all(self, name: _Name) -> list[_Score]:
        weights = [self._get_weight(word) for word in name.words]
        if not weights:
            return []
        similar_words = [self._find_similar(word) for word in name.words]
        found: defaultdict[int, float] = defaultdict(float)
        for weight, similar in zip(weights, similar_words, strict=True):
            best: dict[int, float] = {}
            for word, similarity in similar.items():
                for index in self._entries_by_word[word]:
                    best[index] = max(best.get(index, 0.0), similarity)
            for index, similarity in best.items():
                found[index] += weight * similarity

        scores = []
        for index, value in found.items():
            coverage = value / sum(weights)
            if coverage >= MIN_COVERAGE:
                unexplained = self._get_unexplained(index, similar_words)
                scores.append(_Score(self._entries[index], coverage, unexplained, None))
        return scores

    def _get_weight(self, word: str) -> float:
        """Una palabra rara identifica mejor el producto que «queso» o «pan»."""
        rarity = math.log(1 + len(self._entries) / (1 + self._frequencies[word]))
        return min(7.0, max(1.5, rarity))

    def _find_similar(self, word: str) -> dict[str, float]:
        similarities = {
            candidate: compare_words(word, candidate)
            for candidate in self._words_by_initial[word[0]]
        }
        return {candidate: value for candidate, value in similarities.items() if value > 0}

    def _get_unexplained(self, index: int, similar_words: Sequence[dict[str, float]]) -> float:
        words = [word for word in self._names[index] if word not in OWN_BRANDS]
        total = sum(self._get_weight(word) for word in words)
        missing = sum(
            self._get_weight(word)
            for word in words
            if not any(word in similar for similar in similar_words)
        )
        return missing / total if total else 0.0


def compare_words(short: str, full: str) -> float:
    """Parecido entre una palabra del ticket y una del catálogo, de 0 a 1."""
    if short == full:
        return 1.0
    if short[0].isdigit() or full[0].isdigit():
        return 0.0
    if _get_stem(short) == _get_stem(full):
        return 0.97
    # «MOLID», de «molida».
    if len(short) >= 2 and full.startswith(short):
        return 0.9 if len(short) >= 3 else 0.7
    if len(full) >= 4 and short.startswith(_get_stem(full)):
        return 0.85
    # «Q», de «queso»: ayuda, pero no basta por sí sola.
    if len(short) == 1:
        return 0.45 if full[0] == short else 0.0
    # «CHOC», de «chocolate»; «PIMTO», de «pimiento».
    if len(short) >= 3 and len(full) > len(short) and _is_abbreviation(short, full):
        return 0.55
    # «PIMIETA», de «pimienta».
    if len(short) >= 5 and len(full) >= 5 and short[:4] == full[:4]:
        return 0.5
    return 0.0


def _is_abbreviation(short: str, full: str) -> bool:
    letters = iter(full)
    return short[0] == full[0] and all(letter in letters for letter in short)


def _get_stem(word: str) -> str:
    return re.sub(r"(es|s)$", "", word) if len(word) > 3 else word


def _get_words(text: str) -> list[str]:
    return [
        word for word in split_words(text) if word not in STOP_WORDS and word not in SHORT_WORDS
    ]


def _parse_ticket_name(raw_name: str) -> _Name:
    """Separa las palabras del formato: «YOGUR NATURAL X6» son 6 yogures."""
    text = raw_name.upper()
    pack = PACK.search(text)
    size = SIZE.search(text)
    words = _get_words(SIZE.sub(" ", PACK.sub(" ", text)))
    return _Name(
        # Si solo había un formato, se busca con el nombre completo.
        words=words or _get_words(text),
        pack_count=int(pack.group(1) or pack.group(2)) if pack else None,
        size=(
            float(size.group(1).replace(",", ".")) * SIZE_IN_BASE_UNIT[size.group(2)]
            if size
            else None
        ),
    )


def _get_price_ratio(product: TicketProduct, entry: CatalogEntry) -> float | None:
    price = entry.kilo_price_cents if product.is_per_kilo else entry.price_cents
    if price is None or product.last_price_cents <= 0:
        return None
    return price / product.last_price_cents


def _rate_price(product: TicketProduct, ratio: float | None) -> float:
    if ratio is None:
        return -0.3
    if product.is_tray:
        # El importe de una bandeja depende de su peso: solo descarta lo imposible.
        return 0.1 if 0.75 <= ratio <= 1.33 else -0.15
    if abs(ratio - 1) < 0.001:
        return 0.25
    if 0.9 <= ratio <= 1.12:
        return 0.12
    if CLEAR_PRICE_RATIOS[0] <= ratio <= CLEAR_PRICE_RATIOS[1]:
        return 0.0
    return -0.3


def _rate_section(product: TicketProduct, entry: CatalogEntry) -> float:
    sections = SECTIONS.get(product.category_key or "")
    if sections is None:
        return 0.0
    return 0.08 if entry.section in sections else -0.12


def _rate_format(name: _Name, entry: CatalogEntry) -> float:
    rating = 0.0
    if name.pack_count is not None:
        rating += 0.1 if entry.pack_count == name.pack_count else -0.1
    if name.size is not None and entry.size_milli:
        is_same_size = abs(entry.size_milli / 1000 / name.size - 1) < 0.1
        rating += 0.1 if is_same_size else -0.15
    return rating


def _is_clear(scores: Sequence[_Score]) -> bool:
    if not scores:
        return False
    best = scores[0]
    if len(scores) > 1 and best.total - scores[1].total < CLEAR_MARGIN:
        return False
    ratio = best.price_ratio
    if best.coverage < CLEAR_COVERAGE or ratio is None:
        return False
    is_same_price = abs(ratio - 1) < 0.001
    return is_same_price or (
        CLEAR_PRICE_RATIOS[0] <= ratio <= CLEAR_PRICE_RATIOS[1]
        and best.unexplained <= CLEAR_MAX_UNEXPLAINED
    )
