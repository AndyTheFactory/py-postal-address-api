"""Django forms for user registration with Swiss address autocomplete."""

from django import forms
from django.conf import settings

from postal_address import Flag, PostalAddressClient

from .models import User


class UserRegistrationForm(forms.ModelForm):
    """Registration form with Swiss address autocomplete."""

    address = forms.CharField(
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control autocomplete-input",
                "placeholder": "Start typing street (e.g. Bahnhofstrasse)",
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
        widgets = {
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Email address",
                }
            ),
            "first_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "First name",
                }
            ),
            "last_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Last name",
                }
            ),
            "house_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "House number",
                }
            ),
            "postal_code": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Postal code",
                    "autocomplete": "off",
                    "data-toggle": "zip-autocomplete",
                }
            ),
            "city": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "City",
                    "autocomplete": "off",
                    "data-toggle": "city-autocomplete",
                }
            ),
        }

    def clean(self) -> dict[str, object]:
        """Validate full Swiss address on register submit."""
        cleaned_data = super().clean()

        street = str(cleaned_data.get("address", "")).strip()
        house_number = str(cleaned_data.get("house_number", "")).strip() or None
        postal_code = str(cleaned_data.get("postal_code", "")).strip()
        city = str(cleaned_data.get("city", "")).strip()

        if not street or not postal_code or not city:
            return cleaned_data

        client = PostalAddressClient(country=settings.POSTAL_COUNTRY)
        result = client.validate_address(
            street=street,
            house_number=house_number,
            zip_code=postal_code,
            city=city,
        )
        if result.Flag not in (Flag.IDENTICAL, Flag.CORRECTED):
            raise forms.ValidationError("Address is invalid, please check your input.")
        # Keep normalized values for persistence.
        cleaned_data["address"] = result.Street or street
        cleaned_data["postal_code"] = result.Zipcode or postal_code
        cleaned_data["city"] = result.City or city

        return cleaned_data
