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
