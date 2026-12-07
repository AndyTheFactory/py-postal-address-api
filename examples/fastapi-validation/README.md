# FastAPI User Registration with Swiss Address Validation

This example shows how to build a FastAPI endpoint that validates Swiss user addresses during registration.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set your RapidAPI key:
```bash
export RAPIDAPI_KEY="your_rapidapi_key"
```

3. Run the server:
```bash
python -m uvicorn main:app --reload
```

## API Endpoints

### POST /register
Register a new user with Swiss address validation.

Request:
```json
{
    "email": "user@example.com",
    "first_name": "Alice",
    "last_name": "Müller",
    "street": "Bahnhofstrasse",
    "house_number": "1",
    "postal_code": "8001",
    "city": "Zurich"
}
```

Response (200):
```json
{
    "user_id": "user_123",
    "email": "user@example.com",
    "first_name": "Alice",
    "last_name": "Müller",
    "street": "Bahnhofstrasse",
    "house_number": "1",
    "postal_code": "8001",
    "city": "Zurich",
    "address_validation": {
        "status": "valid",
        "normalized_street": "Bahnhofstrasse",
        "normalized_postal_code": "8001",
        "normalized_city": "Zurich"
    }
}
```

### GET /autocomplete
Get address suggestions for Swiss addresses.

Query param: `q=search_query`

Response:
```json
{
    "suggestions": [
        {
            "label": "Bahnhofstrasse, 8001 Zurich",
            "street": "Bahnhofstrasse",
            "postal_code": "8001",
            "city": "Zurich"
        }
    ]
}
```

## Testing

Use curl or the interactive Swagger UI at http://localhost:8000/docs

```bash
# Register user
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@example.com",
    "first_name": "Alice",
    "last_name": "Müller",
    "street": "Bahnhofstrasse",
    "house_number": "1",
    "postal_code": "8001",
    "city": "Zurich"
  }'

# Get autocomplete suggestions
curl "http://localhost:8000/autocomplete?q=Bahnhof"
```

## Key Features

- Input validation with Pydantic models
- Swiss address validation against RapidAPI
- Automatic address normalization
- Error handling with descriptive messages
- Request/response logging
- Interactive API documentation (Swagger)

## Languages

User-facing message texts (`address_validation.message`, error `detail` values) are returned in English (default and
fallback), German (`de`), French (`fr`), Italian (`it`), Dutch (`nl`), Czech (`cs`) or Slovak (`sk`). Response keys
and status values (`valid`, `invalid`, `error`) never change.

- **How the language is chosen:** the optional `lang` query parameter wins (`/register?lang=de`); otherwise the
  `Accept-Language` header is parsed with q-values (`de-CH,de;q=0.9,en;q=0.5` gives `de`); otherwise English. The
  response carries a `Content-Language` header. Error texts from the address API itself are passed through as is.
- **Adding a language:** add its code to `SUPPORTED_LANGUAGES` and a translation per key in `MESSAGES` in `messages.py`
  (missing translations fall back to English).
- Test: `pip install pytest httpx && pytest` in this folder.
