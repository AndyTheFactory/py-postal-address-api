"""Localization tests; run from this folder with ``pytest`` (needs httpx for the test client)."""

from unittest.mock import patch

import main
import pytest
from fastapi.testclient import TestClient
from messages import negotiate_language, translate

from postal_address import AddressResponse, Flag

client = TestClient(main.app)
BODY = {
    "email": "anna@example.com",
    "first_name": "Anna",
    "last_name": "Muster",
    "street": "Bahnhofstrasse",
    "house_number": "21",
    "postal_code": "8001",
    "city": "Zurich",
}


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setenv("RAPIDAPI_KEY", "test-key")


def valid_result():
    return AddressResponse(Street="Bahnhofstrasse", Zipcode="8001", City="Zürich", Flag=Flag.IDENTICAL)


def test_negotiate_language_uses_q_values_and_region():
    assert negotiate_language("fr-CH, de;q=0.8, en;q=0.5") == "fr"
    assert negotiate_language("ja, de-AT;q=0.7, en;q=0.9") == "en"
    assert negotiate_language("xx, *;q=0.1") == "en"
    assert negotiate_language("de;q=0") == "en"
    assert negotiate_language(None) == "en"
    assert negotiate_language("de", override="sk") == "sk"
    assert negotiate_language("de", override="xx") == "de"


def test_translate_falls_back_to_english():
    assert translate("user_not_found", "xx", user_id="7") == "User 7 not found"


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, "Address validated successfully"),
        ("de-CH,de;q=0.9", "Adresse erfolgreich validiert"),
        ("cs", "Adresa byla úspěšně ověřena"),
    ],
)
def test_register_message_follows_accept_language(header, expected):
    with patch.object(main.PostalAddressClient, "validate_address", return_value=valid_result()):
        response = client.post("/register", json=BODY, headers={"Accept-Language": header} if header else {})
    assert response.status_code == 200
    validation = response.json()["address_validation"]
    assert validation["status"] == "valid"  # schema values stay language independent
    assert validation["message"] == expected


def test_lang_query_overrides_header_and_sets_content_language():
    with patch.object(main.PostalAddressClient, "validate_address", return_value=valid_result()):
        response = client.post("/register?lang=fr", json=BODY, headers={"Accept-Language": "de"})
    assert response.json()["address_validation"]["message"] == "Adresse validée avec succès"
    assert response.headers["content-language"] == "fr"


def test_http_error_detail_is_localized():
    response = client.get("/users/42", headers={"Accept-Language": "nl"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Gebruiker 42 niet gevonden"}
    assert client.get("/users/42").json() == {"detail": "User 42 not found"}
