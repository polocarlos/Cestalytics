"""Descarga del catálogo de Mercadona que publica datania cada semana.

Se descarga entero, solo cuando el usuario lo pide. Así, quien lo sirve no puede
saber qué productos interesan: https://huggingface.co/datasets/datania/mercadona-catalog
"""

import json
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

DATASET = "datasets/datania/mercadona-catalog"
USER_AGENT = "Cestalytics/0.1"
TIMEOUT_SECONDS = 20
# Hay un fichero por subsección, unos 150.
PARALLEL_REQUESTS = 6
MAX_FILE_BYTES = 5 * 1024 * 1024
# El catálogo tiene más de 4.000. Con muchos menos, algo ha fallado.
MIN_PRODUCTS = 1000

type Fetch = Callable[[str], Any]


class CatalogDownloadError(Exception):
    """No se ha podido descargar. El mensaje está escrito para el usuario."""


@dataclass(frozen=True)
class CatalogVersion:
    revision: str
    published_at: datetime


@dataclass(frozen=True)
class DownloadedProduct:
    id: str
    name: str
    section: str
    packaging: str | None
    price_cents: int
    reference_price_cents: int | None
    reference_unit: str | None
    size_milli: int | None
    size_unit: str | None
    pack_count: int | None
    vat_rate_bp: int | None
    is_approximate: bool


class CatalogClient:
    def __init__(
        self, base_url: str, fetch: Fetch | None = None, min_products: int = MIN_PRODUCTS
    ) -> None:
        self._base_url = base_url
        self._fetch = fetch if fetch is not None else _fetch_json
        self._min_products = min_products

    def get_latest_version(self) -> CatalogVersion:
        try:
            data = self._fetch(f"{self._base_url}/api/{DATASET}")
            published_at = datetime.fromisoformat(data["lastModified"])
            revision = str(data["sha"])
        except (URLError, TimeoutError, OSError) as error:
            raise _create_connection_error() from error
        except (KeyError, TypeError, ValueError) as error:
            raise _create_format_error() from error
        # Va en la dirección de los ficheros: solo se admite un identificador de Git.
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise _create_format_error()
        return CatalogVersion(revision, published_at.astimezone(UTC).replace(tzinfo=None))

    def download(self, version: CatalogVersion) -> list[DownloadedProduct]:
        """Descarga todos los productos de una versión, o ninguno si algo falla."""
        files = f"{self._base_url}/{DATASET}/resolve/{version.revision}"
        try:
            sections = [
                (str(section["name"]), int(subsection["id"]))
                for section in self._fetch(f"{files}/categories.json")["results"]
                for subsection in section["categories"]
            ]
            with ThreadPoolExecutor(PARALLEL_REQUESTS) as executor:
                contents = list(
                    executor.map(
                        lambda item: self._fetch(f"{files}/categories/{item[1]}.json"), sections
                    )
                )
            products = {
                product.id: product
                for (section, _), content in zip(sections, contents, strict=True)
                for group in content["categories"]
                for product in (_read_product(item, section) for item in group["products"])
            }
        except (URLError, TimeoutError, OSError) as error:
            raise _create_connection_error() from error
        except (KeyError, TypeError, ValueError) as error:
            raise _create_format_error() from error
        if len(products) < self._min_products:
            raise CatalogDownloadError(
                "El catálogo descargado está incompleto. Se mantiene el que tenías."
            )
        return list(products.values())


def _read_product(item: dict[str, Any], section: str) -> DownloadedProduct:
    prices = item["price_instructions"]
    return DownloadedProduct(
        id=str(item["id"]),
        name=str(item["display_name"]),
        section=section,
        packaging=item.get("packaging"),
        price_cents=_scale(prices["unit_price"], 100),
        reference_price_cents=_scale_optional(prices.get("reference_price"), 100),
        reference_unit=prices.get("reference_format"),
        size_milli=_scale_optional(prices.get("unit_size"), 1000),
        size_unit=prices.get("size_format"),
        pack_count=prices.get("total_units"),
        vat_rate_bp=_scale_optional(prices.get("tax_percentage"), 100),
        is_approximate=bool(prices.get("approx_size")),
    )


def _scale(value: str | float, factor: int) -> int:
    return round(float(value) * factor)


def _scale_optional(value: str | float | None, factor: int) -> int | None:
    return None if value is None else _scale(value, factor)


def _create_connection_error() -> CatalogDownloadError:
    return CatalogDownloadError(
        "No se ha podido descargar el catálogo. Comprueba tu conexión y vuelve a intentarlo."
    )


def _create_format_error() -> CatalogDownloadError:
    return CatalogDownloadError(
        "El catálogo ha cambiado de formato y no se puede leer. Se mantiene el que tenías."
    )


def _fetch_json(url: str) -> Any:  # noqa: ANN401
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        content = response.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Fichero demasiado grande.")
    return json.loads(content)
