"""Localization tests for the batch validator; run from this folder with ``pytest`` (API mocked)."""

import batch_address_validator as bav
import openpyxl
import pytest
from i18n import SUPPORTED_LANGUAGES, TEXTS, get_texts

from postal_address import AddressResponse, Flag


class FakeClient:
    """Answers IDENTICAL for 'Bahnhofstrasse' and NOT_FOUND otherwise."""

    def __init__(self, *args, **kwargs):
        pass

    def validate_address(self, street, house_number, zip_code, city):
        flag = Flag.IDENTICAL if street == "Bahnhofstrasse" else Flag.NOT_FOUND
        return AddressResponse(Street=street, Zipcode=zip_code, City=city, Flag=flag, FlagText="")


@pytest.fixture
def input_file(tmp_path):
    path = tmp_path / "in.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Street", "HouseNumber", "PostalCode", "City"])
    ws.append(["Bahnhofstrasse", "1", "8001", "Zurich"])
    ws.append(["Nowhere", "1", "9999", "Nowhere"])
    ws.append([None, None, None, None])
    wb.save(path)
    return str(path)


def run(input_file, tmp_path, lang):
    out = str(tmp_path / f"out-{lang}.xlsx")
    bav.validate_batch(input_file, out, api_key="x", lang=lang)
    return openpyxl.load_workbook(out)


def test_all_languages_define_the_same_keys():
    assert set(TEXTS) == set(SUPPORTED_LANGUAGES)
    assert all(set(texts) == set(TEXTS["en"]) for texts in TEXTS.values())


def test_unknown_language_falls_back_to_english():
    assert get_texts("xx") is TEXTS["en"]
    assert get_texts("de-CH") is TEXTS["de"]


def test_english_output_is_unchanged(monkeypatch, input_file, tmp_path):
    monkeypatch.setattr(bav, "PostalAddressClient", FakeClient)
    wb = run(input_file, tmp_path, "en")
    ws = wb.worksheets[0]
    assert [c.value for c in ws[1]][4:] == [
        "ValidationStatus",
        "NormalizedStreet",
        "NormalizedPostalCode",
        "NormalizedCity",
        "ErrorMessage",
    ]
    assert ws.cell(row=2, column=5).value == "valid"
    assert ws.cell(row=3, column=5).value == "invalid"


def test_german_headers_statuses_and_legend(monkeypatch, input_file, tmp_path):
    monkeypatch.setattr(bav, "PostalAddressClient", FakeClient)
    wb = run(input_file, tmp_path, "de")
    ws = wb.worksheets[0]
    assert [c.value for c in ws[1]][4:] == [
        "Validierungsstatus",
        "Normalisierte Straße",
        "Normalisierte PLZ",
        "Normalisierter Ort",
        "Fehlermeldung",
    ]
    assert ws.cell(row=2, column=5).value == "gültig"
    assert ws.cell(row=3, column=5).value == "ungültig"
    assert ws.cell(row=3, column=9).value == "Adresse ungültig"
    legend = wb["Legende"]
    assert [c.value for c in legend[1]] == ["Farbe", "Bedeutung"]
    assert legend.max_row == 4
