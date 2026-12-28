from typing import Any
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.services import geocoding
from app.services.geocoding import Geocoder, GeocodingError, Location
from tests.sample_receipts import CLASSIC_RECEIPT, REDUCED_VAT_RECEIPT, REFUND_RECEIPT, make_pdf


class FakeNominatim:
    """Devuelve las respuestas indicadas, en orden, y anota las peticiones."""

    def __init__(self, *responses: list[dict[str, Any]] | Exception) -> None:
        self.responses = list(responses)
        self.queries: list[dict[str, list[str]]] = []

    def fetch(self, url: str) -> list[dict[str, Any]]:
        self.queries.append(parse_qs(urlsplit(url).query))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def make_result(
    postal_code: str = "46999",
    house_number: str | None = "12",
    category: str = "place",
    lat: str = "39.5",
) -> dict[str, Any]:
    address = {"postcode": postal_code}
    if house_number is not None:
        address["house_number"] = house_number
    return {"lat": lat, "lon": "-0.4", "category": category, "address": address}


def find(nominatim: FakeNominatim, address: str = "C/ INVENTADA, 12") -> Location | None:
    return make_geocoder(nominatim).find(address, "46999", "VILLAEJEMPLO", "mercadona")


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geocoding, "SECONDS_BETWEEN_REQUESTS", 0)


def make_geocoder(nominatim: FakeNominatim) -> Geocoder:
    return Geocoder("https://nominatim.test", nominatim.fetch)


def use_nominatim(
    client: TestClient, *responses: list[dict[str, Any]] | Exception
) -> FakeNominatim:
    nominatim = FakeNominatim(*responses)
    client.app.state.api.state.geocoder = make_geocoder(nominatim)  # type: ignore[attr-defined]
    return nominatim


def upload(client: TestClient, *texts: str) -> None:
    files = [("files", (f"{index}.pdf", make_pdf(text))) for index, text in enumerate(texts)]
    assert client.post("/api/imports", files=files).status_code == 200


def test_exact_address_needs_one_request() -> None:
    nominatim = FakeNominatim([make_result()])
    location = find(nominatim)

    assert location is not None
    assert location.is_exact
    assert len(nominatim.queries) == 1
    assert nominatim.queries[0]["street"] == ["C/ INVENTADA, 12"]


@pytest.mark.parametrize(
    "address",
    [
        "C/ INVENTADA, 12",
        "AVDA. INVENTADA, 12",
        "P.º INVENTADA, 12",
        "CR INVENTADA, 12",
        "C/ INVENTADA (POL.IND. FICTICIO), 12",
        "INVENTADA, 12",
    ],
)
def test_next_searches_use_only_the_name_and_number(address: str) -> None:
    nominatim = FakeNominatim([], [], [make_result()])
    location = find(nominatim, address)

    assert location is not None
    assert location.is_exact
    assert nominatim.queries[1]["q"] == ["INVENTADA, 12, 46999 VILLAEJEMPLO"]
    assert nominatim.queries[2]["q"] == ["INVENTADA, 12, 46999"]


def test_street_without_number_is_approximate() -> None:
    # La calle aparece en un código postal vecino.
    location = find(FakeNominatim([], [], [make_result("46998", house_number=None)]))

    assert location is not None
    assert not location.is_exact


def test_exact_result_is_preferred_to_an_earlier_approximate_one() -> None:
    street = make_result(house_number=None, lat="1")
    location = find(FakeNominatim([street], [make_result(lat="2")]))

    assert location is not None
    assert location.is_exact
    assert location.lat == 2


def test_street_with_the_same_name_in_another_city_is_discarded() -> None:
    elsewhere = [make_result(postal_code="29660")]

    assert find(FakeNominatim(elsewhere, elsewhere, elsewhere, [], [])) is None


def test_only_supermarket_in_the_postal_code_is_approximate() -> None:
    shops = [
        make_result("46999", category="shop", lat="1"),
        make_result("46998", category="shop", lat="2"),
        make_result("46999", category="amenity", lat="3"),
    ]
    nominatim = FakeNominatim([], [], [], shops)
    location = find(nominatim)

    assert location is not None
    assert (location.lat, location.is_exact) == (1, False)
    assert nominatim.queries[3]["q"] == ["mercadona, VILLAEJEMPLO"]


def test_several_supermarkets_fall_back_to_the_postal_code() -> None:
    shops = [make_result(category="shop", lat="1"), make_result(category="shop", lat="2")]
    nominatim = FakeNominatim([], [], [], shops, [make_result(house_number=None, lat="3")])
    location = find(nominatim)

    assert location is not None
    assert (location.lat, location.is_exact) == (3, False)
    assert nominatim.queries[4]["postalcode"] == ["46999"]


def test_requests_are_spaced_out(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []
    monkeypatch.setattr(geocoding, "SECONDS_BETWEEN_REQUESTS", 60)
    monkeypatch.setattr("app.services.geocoding.time.sleep", waits.append)
    find(FakeNominatim([], [make_result()]))

    assert waits[0] == 0
    assert 59 < waits[1] <= 60


def test_connection_problems_are_explained() -> None:
    nominatim = FakeNominatim(URLError("sin red"))

    with pytest.raises(GeocodingError, match="no responde"):
        find(nominatim)


def test_stores_count_purchases_and_subtract_refunds(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT, REFUND_RECEIPT, REDUCED_VAT_RECEIPT)
    stores = client.get("/api/stores").json()

    assert [(store["purchase_count"], store["spent_cents"]) for store in stores] == [
        (1, 212),
        (1, 317),
    ]
    assert stores[0]["lat"] is None
    assert len(client.get("/api/stores", params={"start": "2026-01-01"}).json()) == 1


def test_located_store_is_not_searched_again(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    nominatim = use_nominatim(client, [make_result()])

    first = client.post("/api/stores/1/geocode").json()
    second = client.post("/api/stores/1/geocode").json()
    assert first == second
    assert first["location_source"] == "nominatim"
    assert len(nominatim.queries) == 1


def test_store_can_be_placed_by_hand(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    nominatim = use_nominatim(client, [], [], [], [], [])
    assert client.post("/api/stores/1/geocode").status_code == 404

    placed = client.patch("/api/stores/1", json={"lat": 39.1, "lon": -0.2}).json()
    assert (placed["lat"], placed["lon"], placed["location_source"]) == (39.1, -0.2, "manual")

    client.post("/api/stores/1/geocode")
    assert len(nominatim.queries) == 5


def test_failures_do_not_change_the_store(client: TestClient) -> None:
    upload(client, CLASSIC_RECEIPT)
    use_nominatim(client, URLError("sin red"))

    assert client.post("/api/stores/1/geocode").status_code == 502
    assert client.get("/api/stores").json()[0]["lat"] is None
    assert client.patch("/api/stores/1", json={"lat": 91, "lon": 0}).status_code == 422
    assert client.patch("/api/stores/9", json={"lat": 1, "lon": 0}).status_code == 404
