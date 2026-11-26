# CodeGuard AI - Hardened Production Backend Dockerfile
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    PYTHONPATH=/app

# Create non-root user and group
RUN groupadd --gid 10001 codeguard && \
    useradd --uid 10001 --gid codeguard --shell /sbin/nologin --create-home codeguard

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Copy application source (secrets excluded via .dockerignore)
COPY backend/ ./backend/
COPY src/ ./src/
COPY models/ ./models/

# Create runtime data directories owned by non-root user
RUN mkdir -p /app/data/codeguard_db /app/data/uploads /app/data/reports && \
    chown -R codeguard:codeguard /app

USER codeguard

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
