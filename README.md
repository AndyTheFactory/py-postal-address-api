# postal-address-api

Python client for the [AddressPerfect APIs on RapidAPI](https://rapidapi.com/search?term=AddressPerfect%20APIs&sortBy=ByAlphabetical):
address autocomplete, validation and normalization, and zip/city/street lookups for eight European countries.

## Features

- One client for all supported countries; the country is a constructor argument (one RapidAPI host per country)
- Methods for every endpoint RapidAPI serves: `autocomplete`, `validate_address`, `get_city_list`, `get_zip_list`,
  `get_street_list`
- Typed results (`AddressResponse` dataclass, `Flag` enum); new or missing API fields do not break parsing
- A single exception type, `PostalAddressError`, carrying the server's message and HTTP status
  (error bodies, 429 rate limits, gateway and network errors, non-JSON replies)
- Ships `py.typed`; only dependency is `requests`

Not available through RapidAPI: country selection per request, geocoding.

## Supported countries

| Code | API |
|---|---|
| `de` | German Streets |
| `sk` | Slovak Streets |
| `nl` | Dutch Streets |
| `fr` | France Streets |
| `cz` | Czech Streets |
| `ch` | Swiss Streets |
| `be` | Belgium Streets |
| `at` | Austrian Streets |

Subscribe to the API of your country on RapidAPI (a free plan is available) to get a key.

## Installation

```bash
pip install postal-address-api      # or: uv add postal-address-api
```

From a checkout: `uv sync` (add `--extra dev` for development tools).

## API key setup

Set the `RAPIDAPI_KEY` environment variable:

```bash
export RAPIDAPI_KEY="your_key_here"
```

or pass `api_key="..."` to the constructor. For local debugging copy `localdebug/.env.example` to
`localdebug/.env` and fill in the key (`.env` is git-ignored).

## Usage

```python
from postal_address import Flag, PostalAddressClient, PostalAddressError

client = PostalAddressClient(country="ch")  # key from RAPIDAPI_KEY; optional timeout=10.0

# Full-text autocomplete -> list[AddressResponse]
for item in client.autocomplete("Bahnhofstr Zurich"):
    print(item.Street_Long, item.Zipcode, item.City)

# Street prefix, optionally narrowed by zip and/or city -> list[str]
print(client.get_street_list("Bahnhof", zip_code="8001", city="Zürich"))

# City prefix, optionally narrowed by zip -> list[str]
print(client.get_city_list("Zü", zip_code="80"))

# Zip prefix, optionally narrowed by city -> list[str]
print(client.get_zip_list("800", city="Zürich"))

# Validate and normalize an address -> AddressResponse
result = client.validate_address(street="Bahnhofstr", house_number="1", zip_code="8001", city="Zurich")
```

### Validation flags

`validate_address` reports its outcome in `result.Flag`; the `Flag` enum (an `IntEnum`, so it compares equal to the
raw integers) names the values:

| Flag | Value | Meaning |
|---|---|---|
| `Flag.NOT_FOUND` | 0 | address not found |
| `Flag.IDENTICAL` | 1 | found, no correction needed |
| `Flag.CORRECTED` | 2 | found, with corrections |
| `Flag.STREET_NOT_FOUND` | 3 | street not found, but zip code and city are valid |

```python
result = client.validate_address(street="Bahnhofstr", zip_code="8001", city="Zurich")

if result.Flag in (Flag.IDENTICAL, Flag.CORRECTED):
    print("valid:", result.Street, result.Zipcode, result.City)
elif result.Flag == Flag.STREET_NOT_FOUND:
    print("only zip code and city are valid:", result.Zipcode, result.City)
else:
    print("not found:", result.FlagText)
```

`result.HnrValid` is `1` when the house number is confirmed, `0` when not, and `-1` when it was not checked.

### Error handling

All failures raise `PostalAddressError`; `str(exc)` is the message and `exc.status_code` the HTTP status, if any.

```python
try:
    client.get_street_list("Ba")
except PostalAddressError as exc:
    print(exc, exc.status_code)  # e.g. "API error 429: rate limit exceeded (Too many requests)" 429
```

## Running tests

```bash
uv run pytest
```

## Examples

The `examples/` directory has working samples. Each folder has a `requirements.txt` that installs this package from
the checkout (`-e ../..`). They default to Swiss addresses; set `POSTAL_COUNTRY` (for example `de`) to use another
country, and `RAPIDAPI_KEY` for the key.

### 1. Django registration form with autocomplete

`examples/django-registration-form/`: address autocomplete (AJAX) and validation on submit.

```bash
cd examples/django-registration-form
pip install -r requirements.txt
export RAPIDAPI_KEY="your_key_here"
python manage.py migrate
python manage.py runserver
```

### 2. Batch Excel processing

`examples/batch-excel-processing/`: validate addresses from an XLSX file and write colour-coded results.

```bash
cd examples/batch-excel-processing
pip install -r requirements.txt
python create_sample_data.py
python batch_address_validator.py sample_customers.xlsx validated_customers.xlsx
```

### 3. FastAPI validation endpoint

`examples/fastapi-validation/`: `POST /register`, `GET /autocomplete`, `GET /users/{user_id}`, Swagger UI at `/docs`.

```bash
cd examples/fastapi-validation
pip install -r requirements.txt
python main.py     # serves on http://localhost:8200/docs
```

### Docker quickstart

Run the Django and FastAPI examples (and the batch job) with Docker: see [quickstart/](quickstart/README.md).

## Package layout

- `postal_address/` package implementation
- `tests/` unit tests
- `examples/` Django, batch Excel and FastAPI examples
- `localdebug/` functional API tests against the real API (needs a key)
- `pyproject.toml` build and dependency config

