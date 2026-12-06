# Build context: repository root (see docker-compose.yml)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY . /app

# Each requirements.txt installs the package via "-e ../..", so run from its folder.
RUN set -e; for ex in django-registration-form fastapi-validation batch-excel-processing; do \
      (cd /app/examples/$ex && pip install -r requirements.txt); \
    done
