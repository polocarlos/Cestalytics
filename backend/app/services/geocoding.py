"""Búsqueda de las coordenadas de una tienda en Nominatim, de OpenStreetMap.

Solo se envían la dirección de la tienda y el nombre del supermercado. Las
condiciones del servicio piden una petición por segundo como máximo, identificar
la aplicación y guardar los resultados:
https://operations.osmfoundation.org/policies/nominatim/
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

# El tipo de vía a veces confunde a la búsqueda: el ticket puede decir «AVDA.
# INVENTADA» y OpenStreetMap, «Carrer Inventada».
STREET_TYPE = re.compile(
    r"^(?:C/|(?:CALLE|CL|CARRER|CR|AVENIDA|AVINGUDA|AVDA|AV|CARRETERA|CTRA|PASEO|PASSEIG|P\.º"
    r"|PLAZA|PLAÇA|PZA|PL|CAMINO|CAMÍ|RONDA|TRAVESÍA)\b\.?)\s*",
    re.IGNORECASE,
)
# «(POL.IND. FICTICIO)»
PARENTHESES = re.compile(r"\s*\([^)]*\)")
MAX_RESULTS = 10

type Result = dict[str, Any]
type Fetch = Callable[[str], Any]


class GeocodingError(Exception):
    """El servicio no responde. El mensaje está escrito para el usuario."""


@dataclass(frozen=True)
class Location:
    lat: float
    lon: float
    # Falso si solo se ha encontrado la calle, el supermercado o la zona.
    is_exact: bool


class Geocoder:
    def __init__(self, base_url: str, fetch: Fetch | None = None) -> None:
        self._base_url = base_url
        self._fetch = fetch if fetch is not None else _fetch_json
        self._lock = Lock()
        self._last_request_at = float("-inf")

    def find(self, address: str, postal_code: str, city: str, chain: str) -> Location | None:
        """Busca la tienda con varios intentos, de más a menos preciso.

        Ningún resultado se da por bueno sin comprobar que está en la misma zona:
        calles como «París» existen en muchas ciudades.
        """
        street = PARENTHESES.sub("", address)
        name_and_number = STREET_TYPE.sub("", street)

        # 1. La dirección: tal cual, sin el tipo de vía y solo con el código postal.
        nearby_street: Result | None = None
        for parameters in (
            {"street": street, "postalcode": postal_code, "city": city},
            {"q": f"{name_and_number}, {postal_code} {city}"},
            {"q": f"{name_and_number}, {postal_code}"},
        ):
            for result in self._search(**parameters):
                if _is_exact(result, postal_code):
                    return _to_location(result, is_exact=True)
                if nearby_street is None and _is_nearby(result, postal_code):
                    nearby_street = result
        if nearby_street is not None:
            return _to_location(nearby_street, is_exact=False)

        # 2. El supermercado, si solo hay uno de esa cadena en el código postal.
        shops = [
            result
            for result in self._search(q=f"{chain}, {city}")
            if result.get("category") == "shop" and _get_postal_code(result) == postal_code
        ]
        if len(shops) == 1:
            return _to_location(shops[0], is_exact=False)

        # 3. El centro del código postal.
        for result in self._search(postalcode=postal_code):
            if _get_postal_code(result) == postal_code:
                return _to_location(result, is_exact=False)
        return None

    def _search(self, **parameters: str) -> list[Result]:
        query = urlencode(
            {
                **parameters,
                "countrycodes": "es",
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": MAX_RESULTS,
            }
        )
        with self._lock:
            elapsed = time.monotonic() - self._last_request_at
            time.sleep(max(0.0, SECONDS_BETWEEN_REQUESTS - elapsed))
            try:
                results: list[Result] = self._fetch(f"{self._base_url}/search?{query}")
            except (URLError, TimeoutError, ValueError, OSError) as error:
                raise GeocodingError(
                    "OpenStreetMap no responde. Comprueba tu conexión o sitúa la tienda a mano."
                ) from error
            finally:
                self._last_request_at = time.monotonic()
        return results


def _get_postal_code(result: Result) -> str:
    return str(result.get("address", {}).get("postcode", ""))


def _is_exact(result: Result, postal_code: str) -> bool:
    has_number = "house_number" in result.get("address", {})
    return has_number and _get_postal_code(result) == postal_code


def _is_nearby(result: Result, postal_code: str) -> bool:
    """Comprueba que comparten las tres primeras cifras: la misma ciudad o comarca.

    No se exige el código completo porque una calle puede atravesar varios.
    """
    return _get_postal_code(result)[:3] == postal_code[:3]


def _to_location(result: Result, *, is_exact: bool) -> Location:
    return Location(lat=float(result["lat"]), lon=float(result["lon"]), is_exact=is_exact)


def _fetch_json(url: str) -> Any:  # noqa: ANN401
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)
