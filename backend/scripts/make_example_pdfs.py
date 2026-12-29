"""Crea los PDF de ejemplo que se descargan desde la demo.

Uso, desde la carpeta backend: uv run python -m scripts.make_example_pdfs
"""

import random
from datetime import datetime
from pathlib import Path

from app.demo.generator import DEMO_STORES, SEED, format_mercadona_receipt, generate_line
from app.demo.products import DEMO_PRODUCTS
from tests.sample_receipts import make_pdf

OUTPUT_DIR = Path(__file__).parents[2] / "frontend" / "public" / "ejemplos"
MOMENTS = (
    datetime(2026, 9, 5, 11, 20),
    datetime(2026, 9, 12, 18, 45),
    datetime(2026, 9, 19, 12, 5),
)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    generator = random.Random(SEED)
    for index, moment in enumerate(MOMENTS, start=1):
        products = generator.sample(DEMO_PRODUCTS, 14)
        lines = [generate_line(generator, product, product.price_cents) for product in products]
        text = format_mercadona_receipt(DEMO_STORES[0], moment, 900000 + index, lines)
        (OUTPUT_DIR / f"ticket-de-ejemplo-{index}.pdf").write_bytes(make_pdf(text))


if __name__ == "__main__":
    main()
