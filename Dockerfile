FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production \
    DEBUG=false \
    HOST=0.0.0.0 \
    PORT=8000 \
    STREAMLIT_PORT=8501 \
    DATABASE_URL=sqlite:////app/data/incidents.db \
    AUTO_SEED=true \
    SERVICE_MODE=both

WORKDIR /app

# Install curl for container health checks
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-dashboard.txt ./
RUN pip install --upgrade pip && pip install -r requirements-dashboard.txt

COPY . .

RUN mkdir -p /app/data /root/.streamlit \
    && printf '[general]\nemail = ""\n' > /root/.streamlit/credentials.toml \
    && chmod +x /app/scripts/entrypoint.sh

EXPOSE 8000 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${PORT}/health" || exit 1

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
