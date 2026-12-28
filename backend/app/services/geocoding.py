"""Búsqueda de las coordenadas de una tienda en Nominatim, de OpenStreetMap.

Solo se envía la dirección de la tienda. Las condiciones del servicio piden una
petición por segundo como máximo, identificar la aplicación y guardar los
resultados: https://operations.osmfoundation.org/policies/nominatim/
"""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER_AGENT = "Cestalytics/0.1"
SECONDS_BETWEEN_REQUESTS = 1.1
TIMEOUT_SECONDS = 10

# «AVDA. », «C/ », «P.º »: el tipo de vía, que a veces confunde a la búsqueda libre.
STREET_TYPE = re.compile(r"^(?:C/|\w+\.?º?\.?)\s+")

type Fetch = Callable[[str], Any]


class GeocodingError(Exception):
    """El servicio no responde. El mensaje está escrito para el usuario."""


@dataclass(frozen=True)
class Location:
    lat: float
    lon: float
    # Falso si solo se ha encontrado la calle o una dirección cercana.
    is_exact: bool


class Geocoder:
    def __init__(self, base_url: str, fetch: Fetch | None = None) -> None:
        self._base_url = base_url
        self._fetch = fetch if fetch is not None else _fetch_json
        self._lock = Lock()
        self._last_request_at = float("-inf")

    def find(self, address: str, postal_code: str, city: str) -> Location | None:
        """Busca la dirección completa y, si no aparece, prueba sin el tipo de vía."""
        structured = self._search(street=address, postalcode=postal_code, city=city)
        if structured is not None and _is_exact(structured, postal_code):
            return _to_location(structured, is_exact=True)

        name_and_number = STREET_TYPE.sub("", address)
        free_text = self._search(q=f"{name_and_number}, {postal_code} {city}")
        if free_text is not None and _is_exact(free_text, postal_code):
            return _to_location(free_text, is_exact=True)

        # La búsqueda libre puede acabar en otra ciudad: como aproximación solo
        # sirve la estructurada.
        return _to_location(structured, is_exact=False) if structured is not None else None

    def _search(self, **parameters: str) -> dict[str, Any] | None:
        query = urlencode(
            {
                **parameters,
                "countrycodes": "es",
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
            }
        )
        with self._lock:
            elapsed = time.monotonic() - self._last_request_at
            time.sleep(max(0.0, SECONDS_BETWEEN_REQUESTS - elapsed))
            try:
                results = self._fetch(f"{self._base_url}/search?{query}")
            except (URLError, TimeoutError, ValueError, OSError) as error:
                raise GeocodingError(
                    "OpenStreetMap no responde. Comprueba tu conexión o sitúa la tienda a mano."
                ) from error
            finally:
                self._last_request_at = time.monotonic()
        return results[0] if results else None


def _is_exact(result: dict[str, Any], postal_code: str) -> bool:
    address = result.get("address", {})
    return "house_number" in address and address.get("postcode") == postal_code


def _to_location(result: dict[str, Any], *, is_exact: bool) -> Location:
    return Location(lat=float(result["lat"]), lon=float(result["lon"]), is_exact=is_exact)


def _fetch_json(url: str) -> Any:  # noqa: ANN401
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)
