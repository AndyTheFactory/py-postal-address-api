#!/usr/bin/env python
"""Batch validate Swiss customer addresses from Excel.

Usage:
    python batch_address_validator.py input.xlsx output.xlsx [--lang de]

--lang sets the language of the output workbook (en, de, fr, it, nl, cs, sk; default en).

First create a sample file:
    python create_sample_data.py
    python batch_address_validator.py sample_customers.xlsx validated_customers.xlsx
"""

import argparse
import os
import sys
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import PatternFill
except ImportError:
    print("openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)

from i18n import SUPPORTED_LANGUAGES, get_texts

from postal_address import Flag, PostalAddressClient, PostalAddressError

# Input column headers recognised per field (lower case): English plus the supported languages.
STREET_HEADERS = ("street", "strasse", "straße", "rue", "via", "straat", "ulice", "ulica")
HOUSE_NUMBER_HEADERS = (
    "housenumber", "hnr", "numero", "nr", "hausnummer", "numéro", "numero civico", "huisnummer",
    "číslo popisné", "súpisné číslo",
)  # fmt: skip
POSTAL_CODE_HEADERS = ("postalcode", "plz", "zip", "code postal", "cap", "postcode", "psč", "psc")
CITY_HEADERS = ("city", "stadt", "ort", "ville", "citta", "località", "plaats", "obec")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Batch validate Swiss customer addresses from an Excel file.",
        epilog=(
            "Example:\n"
            "  python create_sample_data.py\n"
            "  python batch_address_validator.py sample_customers.xlsx validated_customers.xlsx"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input_file", help="Path to input Excel file (.xlsx)")
    parser.add_argument("output_file", help="Path to output Excel file (.xlsx)")
    parser.add_argument(
        "--api-key",
        dest="api_key",
        default=None,
        help="RapidAPI key (defaults to RAPIDAPI_KEY environment variable)",
    )
    parser.add_argument(
        "--lang",
        default="en",
        choices=SUPPORTED_LANGUAGES,
        help="language of the output workbook: column headers, status texts and legend (default: en)",
    )
    return parser.parse_args()


def validate_batch(input_file: str, output_file: str, api_key: str | None = None, lang: str = "en") -> None:
    """Read addresses from Excel, validate with Swiss API, write results (texts in ``lang``)."""
    t = get_texts(lang)
    api_key = api_key or os.getenv("RAPIDAPI_KEY")
    if not api_key:
        print("Error: RAPIDAPI_KEY environment variable not set.")
        sys.exit(1)

    try:
        client = PostalAddressClient(country=os.getenv("POSTAL_COUNTRY", "ch"), api_key=api_key)
    except PostalAddressError as exc:
        print(f"Error initializing client: {exc}")
        sys.exit(1)

    # Open input workbook
    try:
        wb_in = openpyxl.load_workbook(input_file)
        ws_in = wb_in.active
    except Exception as exc:
        print(f"Error reading input file: {exc}")
        sys.exit(1)

    # Create output workbook
    wb_out = openpyxl.Workbook()
    ws_out = wb_out.active
    ws_out.title = ws_in.title

    # Copy header row and add validation columns
    headers = []
    for cell in ws_in[1]:
        if cell.value:
            headers.append(cell.value)
    headers.extend(
        [
            t["col_status"],
            t["col_street"],
            t["col_postal_code"],
            t["col_city"],
            t["col_error"],
        ]
    )
    ws_out.append(headers)

    # Color codes for output
    valid_fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")  # Light green
    invalid_fill = PatternFill(start_color="FFB6C6", end_color="FFB6C6", fill_type="solid")  # Light red
    error_fill = PatternFill(start_color="FFD700", end_color="FFD700", fill_type="solid")  # Gold

    processed = 0
    valid_count = 0

    # Process each row
    for row_idx, row in enumerate(ws_in.iter_rows(min_row=2, values_only=False), start=2):
        original_values = [cell.value for cell in row]
        if not any(original_values):  # Skip empty rows
            continue

        # Extract address components
        street = None
        house_number = None
        postal_code = None
        city = None

        # Try to find columns by header name
        for col_idx, cell in enumerate(row):
            header = ws_in.cell(row=1, column=col_idx + 1).value
            if header and header.lower() in STREET_HEADERS:
                street = cell.value
            elif header and header.lower() in HOUSE_NUMBER_HEADERS:
                house_number = cell.value
            elif header and header.lower() in POSTAL_CODE_HEADERS:
                postal_code = cell.value
            elif header and header.lower() in CITY_HEADERS:
                city = cell.value

        # Write original values to output
        out_row = list(original_values)

        # Validate address
        if street and postal_code and city:
            try:
                result = client.validate_address(
                    street=street,
                    house_number=house_number,
                    zip_code=postal_code,
                    city=city,
                )
                if result and result.Flag in (Flag.IDENTICAL, Flag.CORRECTED):
                    out_row.extend(
                        [
                            t["status_valid"],
                            result.Street or street,
                            result.Zipcode or postal_code,
                            result.City or city,
                            "",
                        ]
                    )
                    fill = valid_fill
                    valid_count += 1
                elif result:
                    out_row.extend(
                        [
                            t["status_invalid"],
                            street,
                            postal_code,
                            city,
                            result.FlagText or t["msg_not_valid"],
                        ]
                    )
                    fill = invalid_fill
                else:
                    out_row.extend([t["status_invalid"], street, postal_code, city, t["msg_api_failed"]])
                    fill = error_fill
            except PostalAddressError as exc:
                out_row.extend([t["status_error"], street, postal_code, city, str(exc)])
                fill = error_fill
        else:
            out_row.extend([t["status_error"], street or "", postal_code or "", city or "", t["msg_missing_fields"]])
            fill = error_fill

        # Write to output and apply color
        ws_out.append(out_row)
        for col_idx, _ in enumerate(out_row, start=1):
            ws_out.cell(row=row_idx, column=col_idx).fill = fill

        processed += 1
        if processed % 10 == 0:
            print(t["progress"].format(n=processed))

    # Auto-adjust column widths
    for column in ws_out.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except Exception:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws_out.column_dimensions[column_letter].width = adjusted_width

    # Legend sheet: what the row colors mean
    ws_legend = wb_out.create_sheet(t["legend_sheet"])
    ws_legend.append([t["legend_color"], t["legend_meaning"]])
    for fill, text in (
        (valid_fill, t["legend_valid"]),
        (invalid_fill, t["legend_invalid"]),
        (error_fill, t["legend_error"]),
    ):
        ws_legend.append(["", text])
        ws_legend.cell(row=ws_legend.max_row, column=1).fill = fill
    ws_legend.column_dimensions["A"].width = 12
    ws_legend.column_dimensions["B"].width = 70

    # Save output
    try:
        wb_out.save(output_file)
        print("\n" + t["saved"].format(path=output_file))
        print(t["total"].format(n=processed))
        print(t["valid_total"].format(n=valid_count))
        print(t["invalid_total"].format(n=processed - valid_count))
    except Exception as exc:
        print(f"Error writing output file: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    args = parse_args()
    input_file = args.input_file
    output_file = args.output_file

    if not Path(input_file).exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)

    validate_batch(input_file, output_file, api_key=args.api_key, lang=args.lang)
