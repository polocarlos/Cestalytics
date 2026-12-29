"""IPC publicado por el INE.

Va en un fichero de la aplicación para no conectarse a Internet. Se actualiza con
scripts/update_cpi.py.
"""

import json
from enum import StrEnum
from functools import cache
from pathlib import Path

CPI_PATH = Path(__file__).with_name("cpi.json")


class CpiSeries(StrEnum):
    # Alimentos y bebidas no alcohólicas.
    FOOD = "food"
    GENERAL = "general"


@cache
def load_cpi(series: CpiSeries) -> dict[str, float]:
    """Devuelve el índice de cada mes, del más antiguo al más reciente."""
    values: dict[str, float] = json.loads(CPI_PATH.read_text("utf-8"))["series"][series.value]
    return values


def get_cpi_ratio(series: CpiSeries, from_month: str, to_month: str) -> float:
    """Indica por cuánto se multiplicaron los precios entre dos meses.

    El INE publica cada mes a mediados del siguiente: fuera de lo publicado se usa
    el mes más cercano.
    """
    values = load_cpi(series)
    first, last = min(values), max(values)

    def get_value(month: str) -> float:
        return values[min(max(month, first), last)]

    return get_value(to_month) / get_value(from_month)
