"""Guarda en ficheros todas las respuestas que necesita la demo pública.

La demo pública no tiene servidor: la web lee estos ficheros en lugar de la API.
Uso, desde backend/: uv run python -m scripts.export_demo CARPETA
"""

import json
import sys
import tempfile
from collections.abc import Iterator
from datetime import date
from itertools import product
from pathlib import Path

from fastapi.testclient import TestClient

from app.demo.loader import reload_demo
from app.main import create_app
from app.settings import Settings

# Lo comparte con la web, para que ambas usen la misma fecha.
SETTINGS_FILE = Path(__file__).parents[2] / "frontend" / "src" / "publicDemo.json"
PERIOD_PATHS = (
    "/stores",
    "/analytics/summary",
    "/analytics/basket",
    "/analytics/essentials",
    "/analytics/vat",
    "/analytics/price-changes",
)


def main(output_dir: Path) -> None:
    demo_settings = json.loads(SETTINGS_FILE.read_text("utf-8"))
    today = date.fromisoformat(demo_settings["today"])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as database_dir:
        settings = Settings(database_path=Path(database_dir) / "demo.db", static_dir=None)
        app = create_app(settings)
        with TestClient(app, base_url="http://localhost") as client:
            api_state = app.state.api.state
            reload_demo(api_state.engine, api_state.importer, today)
            paths = list(list_paths(client, today, demo_settings["randomPurchases"]))
            for path in paths:
                save_response(client, path, output_dir)
    print(f"Demo pública: {len(paths)} respuestas guardadas.")


def list_paths(client: TestClient, today: date, random_purchases: int) -> Iterator[str]:
    yield from ("/supermarkets", "/categories", "/products", "/receipts", "/prices/index")
    starts = [None, *list_period_starts(today)]
    chains = [None, *(market["key"] for market in client.get("/api/supermarkets").json())]
    for path, start, chain in product(PERIOD_PATHS, starts, chains):
        # En el mismo orden que la web: ver «useFilteredQuery» en queries.ts.
        filters = {"start": start, "chain": chain}
        query = "&".join(f"{name}={value}" for name, value in filters.items() if value)
        yield f"{path}?{query}" if query else path
    for item in client.get("/api/products").json():
        yield f"/products/{item['id']}/prices"
    for receipt in client.get("/api/receipts").json():
        yield f"/receipts/{receipt['id']}"
        yield f"/prices/receipts/{receipt['id']}"
    for seed in range(1, random_purchases + 1):
        yield f"/prices/sample?seed={seed}"


def list_period_starts(today: date) -> list[date]:
    """Inicio de los periodos que ofrece la web: 3 meses, 12 meses y este año."""
    # Un año tiene 12 meses y todos los días de la demo existen en cualquier mes.
    month = today.year * 12 + today.month - 1
    three_months_ago = date((month - 3) // 12, (month - 3) % 12 + 1, today.day)
    return [three_months_ago, today.replace(year=today.year - 1), date(today.year, 1, 1)]


def save_response(client: TestClient, path: str, output_dir: Path) -> None:
    response = client.get(f"/api{path}")
    response.raise_for_status()
    file = output_dir / get_file_name(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(response.content)


def get_file_name(path: str) -> str:
    """Convierte «/stores?start=2026-01-01» en «stores/start=2026-01-01.json».

    La web hace lo mismo en publicDemo.ts.
    """
    return path.removeprefix("/").replace("?", "/") + ".json"


if __name__ == "__main__":
    main(Path(sys.argv[1]))
