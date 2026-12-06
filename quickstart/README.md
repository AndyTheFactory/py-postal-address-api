# Docker quickstart

Runs the examples with Docker, no local Python needed.

## Run

```bash
cd quickstart
cp .env.example .env        # 1. create your env file
# 2. edit .env and set RAPIDAPI_KEY (see below)
docker compose up --build   # 3. start Django and FastAPI
```

- Django registration form: <http://localhost:8000>
- FastAPI Swagger UI: <http://localhost:8001/docs>

Stop with `docker compose down`.

## API key

Subscribe on RapidAPI to the AddressPerfect API for the country you use (free plan available).
One key works for every API you are subscribed to.

## Batch Excel validation

```bash
docker compose --profile batch run --rm batch
```

Generates `sample_customers.xlsx` and writes `validated_customers.xlsx` to `quickstart/data/`
(git-ignored). Without a valid key, rows are reported as `error` with the API message, or the run
stops with a clear message if the key is empty. The sample addresses are Swiss, so use
`POSTAL_COUNTRY=ch` for meaningful results.

## Switch country

Set `POSTAL_COUNTRY` in `.env` to one of `de`, `sk`, `nl`, `fr`, `cz`, `ch`, `be`, `at`
and restart (`docker compose up -d --force-recreate`). Each country is a separate RapidAPI API,
so subscribe to that one. The Django form's autocomplete routes are named `ch-address` but use
the configured country.
