import pytest

from app.categorization.catalog import find_category_key, load_catalog, split_words


def test_names_are_normalized() -> None:
    assert split_words("Q.RALLADO S/LACT Piña") == ["q", "rallado", "s", "lact", "pina"]


def test_category_keys_are_unique() -> None:
    keys = [category.key for category in load_catalog()]

    assert len(keys) == len(set(keys))


@pytest.mark.parametrize(
    ("raw_name", "expected_key"),
    [
        ("TOMATE PERA", "fruit_vegetables"),
        # Dos palabras son más específicas que una.
        ("TOMATE FRITO CASERO", "pantry"),
        # En caso de empate decide el orden del catálogo.
        ("PIZZA DE ATÚN", "prepared"),
        ("PAN DE AGUA", "bread"),
        ("AGUA MINERAL", "water"),
        # El alcohol va aparte: el IPC de alimentos no lo incluye.
        ("CERVEZA PACK", "alcohol"),
        ("REFRESCO COLA", "drinks"),
        # Abreviaturas de Consum. «PAÑ.» son pañuelos, no pan.
        ("PAÑ. COMP.INVENTADOS", "hygiene"),
        ("P.MOLDE INVENTADO", "bread"),
        ("Y.NATURAL INVENTADO", "yogurt_desserts"),
        ("CROQ.INVENTADAS", "prepared"),
        ("GALLETAS DE AVENA", "pastries"),
        ("PATATA MALLA", "fruit_vegetables"),
        ("PATATAS ONDULADAS", "sweets_snacks"),
        ("CACAHUETE CON SAL", "nuts"),
        ("COCKTAIL TOSTADO", "nuts"),
        # El chocolate con frutos secos es un dulce.
        ("CHOCOLATE ALMENDRAS", "sweets_snacks"),
        ("CACAHUETE CHOCOLATE", "sweets_snacks"),
        ("ACEITUNA RELLENA ANCHOA", "preserves"),
        ("BANDERILLAS", "preserves"),
        ("ANCHOA EN OLIVA", "fish"),
        ("TOMATE FRITO", "pantry"),
        ("ARTÍCULO DESCONOCIDO", None),
        # Las palabras deben coincidir enteras, salvo con asterisco.
        ("PANTALLA", None),
    ],
)
def test_finds_the_most_specific_category(raw_name: str, expected_key: str | None) -> None:
    assert find_category_key(raw_name) == expected_key
