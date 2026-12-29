import pytest

from app.services.catalog_matching import (
    CatalogEntry,
    CatalogMatcher,
    TicketProduct,
    compare_words,
)


def make_entry(
    entry_id: str,
    name: str,
    price_cents: int,
    section: str = "Postres y yogures",
    pack_count: int | None = None,
    size_milli: int | None = None,
) -> CatalogEntry:
    return CatalogEntry(entry_id, name, section, None, price_cents, None, size_milli, pack_count)


CATALOG = [
    make_entry("1", "Yogur natural Hacendado", 100, pack_count=6),
    make_entry("2", "Yogur griego natural Hacendado", 145, pack_count=6),
    make_entry("3", "Queso untar suave de vaca Hacendado", 140, "Charcutería y quesos"),
    make_entry("4", "Queso untar light de vaca Hacendado", 140, "Charcutería y quesos"),
    make_entry("5", "Pimienta negra molida Hacendado", 130, "Aceite, especias y salsas"),
    make_entry("6", "Guacamole Hacendado", 210, "Pizzas y platos preparados", size_milli=200),
    make_entry("7", "Guacamole Hacendado", 395, "Pizzas y platos preparados", size_milli=500),
    make_entry("8", "Taquitos de jamón Incarlopsa", 265, "Charcutería y quesos"),
    make_entry("9", "Mini taquitos de jamón Incarlopsa", 265, "Charcutería y quesos"),
]


def make_product(raw_name: str, price_cents: int, category_key: str | None) -> TicketProduct:
    return TicketProduct(1, raw_name, category_key, price_cents, False, False)


@pytest.mark.parametrize(
    ("short", "full", "expected"),
    [
        ("queso", "queso", 1),
        ("huevos", "huevo", 0.97),
        ("molid", "molida", 0.9),
        ("choc", "chocolate", 0.9),
        ("pimto", "pimiento", 0.55),
        ("q", "queso", 0.45),
        ("pan", "leche", 0),
        ("100", "1000", 0),
    ],
)
def test_words_are_compared_with_their_abbreviations(
    short: str, full: str, expected: float
) -> None:
    assert compare_words(short, full) == expected


@pytest.mark.parametrize(
    ("raw_name", "price_cents", "category_key", "expected_id"),
    [
        ("YOGUR NATURAL X6", 100, "yogurt_desserts", "1"),
        # El mismo nombre en dos tamaños: decide el formato, y después el precio.
        ("GUACAMOLE 500 GR", 395, "prepared", "7"),
        ("GUACAMOLE", 210, "prepared", "6"),
    ],
)
def test_clear_matches(
    raw_name: str, price_cents: int, category_key: str, expected_id: str
) -> None:
    result = CatalogMatcher(CATALOG).match(make_product(raw_name, price_cents, category_key))

    assert result.is_clear
    assert result.candidate_ids[0] == expected_id


@pytest.mark.parametrize(
    ("raw_name", "price_cents", "category_key", "expected_id"),
    [
        ("Q. UNTAR SUAVE", 140, "deli", "3"),
        ("PIMIETA NEGRA MOLID", 115, "pantry", "5"),
        ("GRIEGO NATURAL P-6", 155, "yogurt_desserts", "2"),
    ],
)
def test_abbreviated_names_find_the_best_candidate(
    raw_name: str, price_cents: int, category_key: str, expected_id: str
) -> None:
    result = CatalogMatcher(CATALOG).match(make_product(raw_name, price_cents, category_key))

    assert result.candidate_ids[0] == expected_id


def test_similar_candidates_are_left_to_the_user() -> None:
    result = CatalogMatcher(CATALOG).match(make_product("TAQUITO JAMON", 265, "deli"))

    assert not result.is_clear
    assert set(result.candidate_ids) == {"8", "9"}


def test_a_very_different_price_is_not_clear() -> None:
    matcher = CatalogMatcher(CATALOG)

    assert not matcher.match(make_product("YOGUR NATURAL", 900, "yogurt_desserts")).is_clear
    assert matcher.match(make_product("ARTICULO RARO", 100, None)).candidate_ids == []


def test_search_ignores_accents_and_price() -> None:
    assert CatalogMatcher(CATALOG).search("taquitos jamon", limit=1) == ["8"]
