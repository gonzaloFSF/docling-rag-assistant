# syntax=docker/dockerfile:1

# Multi-stage Dockerfile: build SPA, package API runtime, optionally package nginx gateway image.
#
# Targets:
#   web     — SPA static bundle (`npm run build`).
#   api     — FastAPI websocket service plus Milvus-lite dependencies.
#   gateway — nginx alpine front-end serving the SPA plus `/ws`, `/openapi.json`, `/docs`, `/redoc` proxies to `api:8000`.
#
# Compose example:
#   docker compose -f docker/docker-compose.yml build

##############################################
# Frontend production bundle (Vite)
##############################################
FROM node:22-bookworm-slim AS web

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


##############################################
# Python API image
##############################################
FROM python:3.12-slim-bookworm AS api

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        libgl1 \
        libglib2.0-0 \
        libmagic1 \
        poppler-utils \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/venv/bin:${PATH}"

RUN python -m venv /venv

WORKDIR /app

COPY requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY docker/entrypoint-api.sh ./docker/entrypoint-api.sh
COPY data/samples ./data/samples
RUN cp src/config/config.example.yml src/config/config.yml

EXPOSE 8000

ENTRYPOINT ["bash", "/app/docker/entrypoint-api.sh"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:8000/openapi.json" >/dev/null || exit 1


##############################################
# Optional nginx ingress (paired with Compose)
##############################################
FROM nginx:stable-alpine AS gateway

COPY docker/nginx/site.conf /etc/nginx/conf.d/default.conf

COPY --from=web /frontend/dist /usr/share/nginx/html

EXPOSE 80
