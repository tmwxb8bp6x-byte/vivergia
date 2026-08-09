FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV VIVERGIA_SEED_MODE=demo
ENV CANALE_INVIO=manuale
ENV VIVERGIA_STORAGE_DIR=/app/storage
ENV VIVERGIA_DATABASE_URL=sqlite:////app/storage/vivergia_staging.sqlite3

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libcairo2 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libgdk-pixbuf-2.0-0 \
        libffi8 \
        shared-mime-info \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY . /app

EXPOSE 8765

CMD ["sh", "-c", "alembic upgrade head && uvicorn ${VIVERGIA_APP_MODULE:-backend.app}:app --host 0.0.0.0 --port ${PORT:-8765}"]
