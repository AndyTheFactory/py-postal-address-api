# Django Registration Form with Swiss Address Autocomplete

This is a standalone Django app example. You can run it directly from this folder.

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Configure your API key:

```bash
export RAPIDAPI_KEY="your_rapidapi_key"
```

3. Run database migrations:

```bash
python manage.py migrate
```

4. Start the server:

```bash
python manage.py runserver
```

5. Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/register/`

## Project Structure

- `manage.py` - Django entrypoint
- `standalone_project/` - Django project settings and root URLs
- `registration_app/` - App code (models, forms, views, urls, templates)

## Behavior

1. User types a Swiss address prefix (for example `Bahnhofstrasse`).
2. Frontend calls `GET /api/ch-address/autocomplete/?q=...`.
3. Suggestions populate a dropdown.
4. Selecting a suggestion fills postal code and city.
5. On submit, the backend validates the address with `/validateaddress`:
   - **Found as entered** (Flag 1): stored in the API's spelling.
   - **Corrected** (Flag 2) with `RatingOverall` >= `ADDRESS_MIN_RATING` (env, default 80): the corrected
     address is stored, e.g. `Bahnhofsrasse 21, 8001 Zurich` is saved as `Bahnhofstrasse 21, 8001 Zürich`.
     The success page shows what was saved.
   - **Corrected with a lower score**: rejected with "Did you mean ...?" so the user can confirm.
   - **Not found** (Flag 0) or **street not found** (Flag 3): rejected.
   - **API unreachable**: stored as entered (fail open), with a warning in the log.

Run the form tests (API mocked): `python manage.py test registration_app`.

## Languages

The UI (form labels, help texts, validation and success messages, autocomplete hints) is available in English
(default and fallback), German (`de`), French (`fr`), Italian (`it`), Dutch (`nl`), Czech (`cs`) and Slovak (`sk`).

- **How the language is chosen:** the user's locale, not the address country. Django's `LocaleMiddleware` uses the
  language stored by the switcher (session/cookie) and otherwise the browser's `Accept-Language` header; anything
  unsupported falls back to English. The language selector at the top of each page posts to Django's `set_language`
  view (`/i18n/setlang/`).
- **Where the texts live:** `locale/<lang>/LC_MESSAGES/django.po`, compiled to `django.mo`. The compiled `.mo` files
  are committed on purpose (the Docker image has no gettext).
- **Adding a language:** add it to `LANGUAGES` in `standalone_project/settings.py`, then (gettext installed)
  `django-admin makemessages -l <code>`, translate `locale/<code>/LC_MESSAGES/django.po`, run
  `django-admin compilemessages` and commit the `.mo`. After editing strings in code or templates, re-run
  `makemessages` for all languages (`-a`).
- Test: `python manage.py test registration_app` (includes `Accept-Language: de` and language-switch checks).
