# Digest-pinned: the tag is rebuilt upstream. Refresh with:
#   docker image inspect python:3.14-slim --format '{{index .RepoDigests 0}}'
FROM python:3.14-slim@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    WORKERS=3 \
    THREADS=2

WORKDIR /app

# curl only fetches the NodeSource script, then is purged with libcurl.
RUN set -eux \
    && apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL https://deb.nodesource.com/setup_26.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && apt-get upgrade -y \
    && apt-get purge -y --auto-remove curl \
    && rm -rf /var/lib/apt/lists/*

# Regenerate after editing requirements.txt:
#   uv pip compile requirements.txt --generate-hashes --python-version 3.14 \
#     --no-header -o requirements.lock
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY swaggerapi.yaml encrypt_service.py pdf_generator_bridge.mjs ./
COPY core/ ./core/
COPY routes/ ./routes/
COPY pdf-generator/dist ./pdf-generator/dist

EXPOSE ${PORT}

CMD ["sh", "-c", "gunicorn --workers ${WORKERS} --threads ${THREADS} --preload --bind 0.0.0.0:${PORT} encrypt_service:app"]
