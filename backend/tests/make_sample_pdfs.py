"""Crea PDF inventados para las pruebas de la interfaz.

Uso: python -m tests.make_sample_pdfs CARPETA
"""

import sys
from pathlib import Path

from tests.sample_receipts import (
    CLASSIC_RECEIPT,
    CONSUM_RECEIPT,
    make_pdf,
    make_scanned_pdf,
    make_simple_receipt,
)


def main(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "compra-1.pdf": make_pdf(make_simple_receipt(5, [("PAN", 100), ("COSA RARA", 300)])),
        "compra-2.pdf": make_pdf(make_simple_receipt(12, [("PAN", 110), ("LECHE", 90)])),
        "compra-3.pdf": make_pdf(make_simple_receipt(19, [("PAN", 125), ("LECHE", 90)])),
        "compra-4.pdf": make_pdf(CLASSIC_RECEIPT),
        "consum.pdf": make_pdf(CONSUM_RECEIPT),
        "escaneado.pdf": make_scanned_pdf(),
    }
    for name, content in files.items():
        (output_dir / name).write_bytes(content)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
