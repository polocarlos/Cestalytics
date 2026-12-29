"""Servidor con un catálogo inventado, para las pruebas de navegador.

Uso: python -m tests.fake_catalog PUERTO
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


def make_item(item_id: int, name: str, price: str, tax: str = "4.000") -> dict[str, Any]:
    return {
        "id": str(item_id),
        "display_name": name,
        "packaging": "Paquete",
        "price_instructions": {
            "unit_price": price,
            "reference_price": price,
            "reference_format": "kg",
            "unit_size": 1.0,
            "size_format": "kg",
            "total_units": None,
            "tax_percentage": tax,
            "approx_size": False,
        },
    }


ITEMS = [
    make_item(1, "Pan de prueba inventado", "1.25"),
    make_item(2, "Leche entera inventada", "0.95"),
    make_item(3, "Leche desnatada inventada", "0.95"),
    # Relleno: la aplicación rechaza un catálogo demasiado pequeño.
    *(make_item(1000 + number, f"Relleno {number}", "9.99") for number in range(1200)),
]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        content = json.dumps(self._get_content()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(content)

    def _get_content(self) -> dict[str, Any]:
        if self.path.endswith("/categories.json"):
            return {"results": [{"name": "Panadería y pastelería", "categories": [{"id": 1}]}]}
        if "/categories/" in self.path:
            return {"categories": [{"products": ITEMS}]}
        return {"sha": "a" * 40, "lastModified": "2026-12-28T06:49:15.000Z"}

    def log_message(self, format: str, *args: object) -> None:
        """Sin registro: ensuciaría la salida de las pruebas."""


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
