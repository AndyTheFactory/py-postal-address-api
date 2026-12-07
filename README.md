# postal-address-api

Python client for the [AddressPerfect APIs on RapidAPI](https://rapidapi.com/search/Commerce?term=addressperfect&sortBy=ByRelevance):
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

## Before you start: subscribe for free to an AddressPerfect API

To use this package you need a subscription to at least one of the
[AddressPerfect APIs on RapidAPI](https://rapidapi.com/search/Commerce?term=addressperfect&sortBy=ByRelevance).
Each country is a separate API with its own host; subscribe to every country you want to support. One RapidAPI key
works for all of your subscriptions.

| Country | `country=` | RapidAPI API | Host |
|---|---|---|---|
| Austria | `at` | [AddressPerfect Austrian Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-austrian-streets) | `addressperfect-austrian-streets.p.rapidapi.com` |
| Belgium | `be` | [AddressPerfect Belgium Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-belgium-streets) | `addressperfect-belgium-streets.p.rapidapi.com` |
| Switzerland | `ch` | [AddressPerfect Swiss Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-swiss-streets) | `addressperfect-swiss-streets.p.rapidapi.com` |
| Czech Republic | `cz` | [AddressPerfect Czech Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-czech-streets) | `addressperfect-czech-streets.p.rapidapi.com` |
| Germany | `de` | [AddressPerfect German Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-german-streets) | `addressperfect-german-streets.p.rapidapi.com` |
| France | `fr` | [AddressPerfect France Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-france-streets) | `addressperfect-france-streets.p.rapidapi.com` |
| Netherlands | `nl` | [AddressPerfect Dutch Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-dutch-streets) | `addressperfect-dutch-streets.p.rapidapi.com` |
| Slovakia | `sk` | [AddressPerfect Slovak Streets](https://rapidapi.com/AndyTheFactory/api/addressperfect-slovak-streets) | `addressperfect-slovak-streets.p.rapidapi.com` |

Each of them offers city, zip code and street autocomplete and the validation and correction of existing addresses.
A ninth listing, [AddressPerfect International Zipcodes](https://rapidapi.com/AndyTheFactory/api/addressperfect-international-zipcodes),
covers postal codes and cities (no streets) for all countries; it has different endpoints and is not used by this
package.

### How to subscribe

1. Create a free account, or log in, at [rapidapi.com](https://rapidapi.com).
2. Open the API of your country (links above) and go to its **Pricing** tab.
3. Pick a plan (there is a free one) and click **Subscribe**. Every AddressPerfect API has a free plan, enough for testing and development;
   you can upgrade later.
4. Copy your key: it is the `X-RapidAPI-Key` value in the code snippets on the API's **Playground** page (also under
   **Apps → your app → Authorization** in the RapidAPI dashboard).
5. Repeat steps 2–3 for any other country you need; the key stays the same.

## Try it

The fastest way to see the package working is the [Docker quickstart](quickstart/README.md): copy
`quickstart/.env.example` to `quickstart/.env`, put your key in it and start the Django and FastAPI examples (and the batch Excel job) with one command.

The code in `examples/` is meant as a starting point: you can use it directly as it is, or copy it into your
project and change it as needed.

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

### Languages

The example UIs and messages are localized in English (default and fallback), German, French, Italian, Dutch, Czech
and Slovak, the official languages of the supported countries. The language follows the user's locale, not the
address country: the Django example uses `LocaleMiddleware` (`Accept-Language`, plus a language switcher), the FastAPI
example uses `Accept-Language` or `?lang=`, and the batch job uses `--lang`. Each example README explains how to add a
language. The `postal_address` library itself is not localized: its error messages are developer-facing and API data
is returned as the server sends it.

### Docker quickstart

Run the Django and FastAPI examples (and the batch job) with Docker: see [quickstart/](quickstart/README.md).

## Package layout

- `postal_address/` package implementation
- `tests/` unit tests
- `examples/` Django, batch Excel and FastAPI examples
- `localdebug/` functional API tests against the real API (needs a key)
- `pyproject.toml` build and dependency config
