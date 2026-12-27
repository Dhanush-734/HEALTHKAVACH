# Multi-stage single container build for HEALTH KAVACH AI
# Compatible with Hugging Face Spaces (PORT=7860, UID 1000), Railway, Render, and Docker.

FROM node:20-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    APP_ENV=production \
    APP_PHASE=4 \
    CLINIQ_RAW_DATA_DIR=/dataset \
    CLINIQ_PROCESSED_DATA_DIR=/app/data/processed \
    CLINIQ_DUCKDB_PATH=/app/data/processed/cliniq.duckdb \
    CLINIQ_REPORTS_DIR=/app/reports \
    FRONTEND_DIST_DIR=/app/frontend/dist \
    PYTHONPATH=/app/backend

RUN useradd -m -u 1000 appuser
WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY run.py ./run.py
COPY scripts ./scripts
COPY data/README.md ./data/README.md
COPY reports/README.md ./reports/README.md
COPY reports/design_and_limitations.md ./reports/design_and_limitations.md
COPY reports/final_verification_report.md ./reports/final_verification_report.md
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN mkdir -p /app/data/processed /app/reports /dataset /data/processed /data/reports \
    && chown -R 1000:1000 /app /dataset /data

USER 1000
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=360s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"7860\")}/api/v1/health')"]

ENTRYPOINT ["python", "/app/scripts/docker_entrypoint.py"]
