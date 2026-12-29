"""Actualiza el IPC guardado en la aplicación con los datos publicados por el INE.

Uso, desde backend/: uv run python -m scripts.update_cpi
"""

import json
from typing import Any
from urllib.request import urlopen

from app.services.cpi import CPI_PATH, CpiSeries

# Series mensuales nacionales, según la clasificación ECOICOP versión 2.
INE_SERIES = {CpiSeries.FOOD: "IPC290755", CpiSeries.GENERAL: "IPC290751"}
EXPECTED_NAMES = {
    CpiSeries.FOOD: "Nacional. Alimentos y bebidas no alcohólicas. Índice.",
    CpiSeries.GENERAL: "Nacional. Índice general. Índice.",
}
FIRST_DAY = "20230101"
URL = "https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{code}?date={first_day}:&tip=A"


def download_series(series: CpiSeries) -> dict[str, float]:
    with urlopen(URL.format(code=INE_SERIES[series], first_day=FIRST_DAY), timeout=60) as response:
        data: dict[str, Any] = json.load(response)
    name = data["Nombre"].strip()
    if name != EXPECTED_NAMES[series]:
        raise SystemExit(f"El INE ha cambiado la serie {INE_SERIES[series]}: ahora es «{name}».")
    values = {
        f"{item['Anyo']}-{int(item['T3_Periodo'].removeprefix('M')):02}": item["Valor"]
        for item in data["Data"]
        if item["Valor"] is not None
    }
    return dict(sorted(values.items()))


def main() -> None:
    series = {name.value: download_series(name) for name in CpiSeries}
    content = {
        "source": "Instituto Nacional de Estadística (INE), www.ine.es",
        "series": series,
    }
    CPI_PATH.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"IPC actualizado hasta {max(series[CpiSeries.FOOD.value])}.")


if __name__ == "__main__":
    main()
