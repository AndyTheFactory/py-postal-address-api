"""Django forms for user registration with Swiss address autocomplete."""

import logging

from django import forms
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from postal_address import Flag, PostalAddressClient, PostalAddressError

from .models import User

logger = logging.getLogger(__name__)


class UserRegistrationForm(forms.ModelForm):
    """Registration form with Swiss address autocomplete."""

    address = forms.CharField(
        required=True,
        label=_("Street"),
        help_text=_(
            "Street suggestions are narrowed by postal code and city; "
            "once either is filled, suggestions start from the first letter."
        ),
        widget=forms.TextInput(
            attrs={
                "class": "form-control autocomplete-input",
                "placeholder": _("Start typing street (e.g. Bahnhofstrasse)"),
                "autocomplete": "off",
                "data-toggle": "street-autocomplete",
            }
        ),
    )

    class Meta:
        """Meta options for the UserRegistrationForm.

        Defines the model, fields, and widgets used in the form.
        """

        model = User
        fields = ["email", "first_name", "last_name", "house_number", "postal_code", "city"]
        labels = {
            "email": _("Email"),
            "first_name": _("First name"),
            "last_name": _("Last name"),
            "house_number": _("House number"),
            "postal_code": _("Postal code"),
            "city": _("City"),
        }
        help_texts = {
            "postal_code": _("Start typing the postal code to see suggestions."),
            "city": _("Pick the city before selecting the street."),
        }
        widgets = {
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("Email address"),
                }
            ),
            "first_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("First name"),
                }
            ),
            "last_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("Last name"),
                }
            ),
            "house_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("House number"),
                }
            ),
            "postal_code": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("Postal code"),
                    "autocomplete": "off",
                    "data-toggle": "zip-autocomplete",
                }
            ),
            "city": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("City"),
                    "autocomplete": "off",
                    "data-toggle": "city-autocomplete",
                }
            ),
        }

    def clean(self) -> dict[str, object]:
        """Validate the address on submit and store the API's corrected version.

        - Flag IDENTICAL: accepted, stored in the API's spelling.
        - Flag CORRECTED with RatingOverall >= ADDRESS_MIN_RATING: the corrected
          address is stored (e.g. "Bahnhofsrasse 21" -> "Bahnhofstrasse 21").
        - Flag CORRECTED below the threshold: rejected with the proposal shown.
        - Anything else: rejected.
        If the API is unreachable the address is stored as entered (fail open).
        """
        cleaned_data = super().clean()
        self.address_corrected = False

        street = str(cleaned_data.get("address", "")).strip()
        house_number = str(cleaned_data.get("house_number", "")).strip()
        postal_code = str(cleaned_data.get("postal_code", "")).strip()
        city = str(cleaned_data.get("city", "")).strip()

        if not street or not postal_code or not city:
            return cleaned_data

        try:
            result = PostalAddressClient(country=settings.POSTAL_COUNTRY).validate_address(
                street=street,
                house_number=house_number or None,
                zip_code=postal_code,
                city=city,
            )
        except PostalAddressError as exc:
            logger.warning("Address validation unavailable, storing input as entered: %s", exc)
            return cleaned_data

        proposal = {
            "address": result.Street_Long or result.Street or street,
            "house_number": result.Hnr or house_number,
            "postal_code": result.Zipcode or postal_code,
            "city": result.City or city,
        }
        rating = result.RatingOverall or 0

        if result.Flag == Flag.CORRECTED and rating < settings.ADDRESS_MIN_RATING:
            raise forms.ValidationError(
                _("Address not found as entered. Did you mean %(proposal)s?"),
                params={"proposal": format_address(proposal)},
                code="address_low_confidence",
            )
        if result.Flag not in (Flag.IDENTICAL, Flag.CORRECTED):
            raise forms.ValidationError(
                _("Address not found, please check street, postal code and city."),
                code="address_not_found",
            )

        self.address_corrected = format_address(proposal) != format_address(
            {"address": street, "house_number": house_number, "postal_code": postal_code, "city": city}
        )
        cleaned_data.update(proposal)
        return cleaned_data


def format_address(parts: dict[str, str]) -> str:
    """One-line address, e.g. 'Bahnhofstrasse 21, 8001 Zürich'."""
    street = f"{parts['address']} {parts['house_number']}".strip()
    return f"{street}, {parts['postal_code']} {parts['city']}"
