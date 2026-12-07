"""Form-processing tests with the address API mocked."""

from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from postal_address import AddressResponse, Flag, PostalAddressError

from .models import User

VALIDATE = "registration_app.forms.PostalAddressClient.validate_address"
FORM = {
    "email": "anna@example.com",
    "first_name": "Anna",
    "last_name": "Muster",
    "address": "Bahnhofsrasse",
    "house_number": "21",
    "postal_code": "8001",
    "city": "Zurich",
}


def api_result(flag: int, rating: int) -> AddressResponse:
    return AddressResponse(
        Street="Bahnhofstrasse",
        Street_Long="Bahnhofstrasse",
        Hnr="21",
        Zipcode="8001",
        City="Zürich",
        Country="CH",
        Flag=flag,
        RatingOverall=rating,
    )


@override_settings(ADDRESS_MIN_RATING=80)
class RegistrationAddressTests(TestCase):
    def post(self):
        return self.client.post(reverse("register"), FORM, follow=True)

    @patch(VALIDATE, return_value=api_result(Flag.CORRECTED, 96))
    def test_high_score_correction_is_stored(self, _):
        response = self.post()
        user = User.objects.get(email="anna@example.com")
        self.assertEqual(
            (user.street, user.house_number, user.postal_code, user.city),
            ("Bahnhofstrasse", "21", "8001", "Zürich"),
        )
        self.assertContains(response, "Address corrected and saved as: Bahnhofstrasse 21, 8001 Zürich")

    @patch(VALIDATE, return_value=api_result(Flag.CORRECTED, 60))
    def test_low_score_correction_is_rejected_with_proposal(self, _):
        response = self.post()
        self.assertFalse(User.objects.exists())
        self.assertContains(response, "Did you mean Bahnhofstrasse 21, 8001 Zürich?")

    @patch(VALIDATE, return_value=api_result(Flag.NOT_FOUND, 0))
    def test_not_found_is_rejected(self, _):
        response = self.post()
        self.assertFalse(User.objects.exists())
        self.assertContains(response, "Address not found")

    @patch(VALIDATE, return_value=api_result(Flag.STREET_NOT_FOUND, 50))
    def test_street_not_found_is_rejected(self, _):
        self.post()
        self.assertFalse(User.objects.exists())

    @patch(VALIDATE, side_effect=PostalAddressError("unreachable"))
    def test_api_down_stores_input_as_entered(self, _):
        self.post()
        self.assertEqual(User.objects.get().street, "Bahnhofsrasse")


@override_settings(ADDRESS_MIN_RATING=80)
class RegistrationLocalizationTests(TestCase):
    def test_default_language_is_english(self):
        response = self.client.get(reverse("register"))
        self.assertContains(response, "Postal code")
        self.assertContains(response, '<html lang="en">')

    def test_accept_language_german_translates_form(self):
        response = self.client.get(reverse("register"), headers={"accept-language": "de-CH,de;q=0.9,en;q=0.5"})
        self.assertContains(response, '<html lang="de">')
        for text in ("PLZ", "Ort", "Straße", "Hausnummer", "Vorname", "Registrieren", "Keine Vorschläge gefunden."):
            self.assertContains(response, text)

    def test_unsupported_language_falls_back_to_english(self):
        response = self.client.get(reverse("register"), headers={"accept-language": "ja"})
        self.assertContains(response, "House number")

    def test_every_language_has_translated_labels(self):
        for lang, city, street in [
            ("de", "Ort", "Straße"),
            ("fr", "Ville", "Rue"),
            ("it", "Località", "Via"),
            ("nl", "Plaats", "Straat"),
            ("cs", "Obec", "Ulice"),
            ("sk", "Obec", "Ulica"),
        ]:
            with self.subTest(lang=lang):
                response = self.client.get(reverse("register"), headers={"accept-language": lang})
                self.assertContains(response, f'<label for="id_city">{city}</label>', html=True)
                self.assertContains(response, f'<label for="id_address">{street}</label>', html=True)

    def test_set_language_switches_and_persists(self):
        response = self.client.post(reverse("set_language"), {"language": "fr", "next": "/"}, follow=True)
        self.assertContains(response, "Code postal")

    @patch(VALIDATE, return_value=api_result(Flag.CORRECTED, 60))
    def test_validation_error_is_translated(self, _):
        response = self.client.post(reverse("register"), FORM, headers={"accept-language": "de"})
        self.assertFalse(User.objects.exists())
        self.assertContains(response, "Meinten Sie Bahnhofstrasse 21, 8001 Zürich?")

    @patch(VALIDATE, return_value=api_result(Flag.CORRECTED, 96))
    def test_success_message_is_translated(self, _):
        response = self.client.post(reverse("register"), FORM, headers={"accept-language": "de"}, follow=True)
        self.assertContains(response, "Adresse korrigiert und gespeichert als: Bahnhofstrasse 21, 8001 Zürich")
