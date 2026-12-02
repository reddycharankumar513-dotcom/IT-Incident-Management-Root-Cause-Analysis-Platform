#!/usr/bin/env sh
set -eu

python scripts/init_db.py

if [ "${AUTO_SEED:-false}" = "true" ]; then
    python -c "
from app.database import SessionLocal
from app.models.incident import Incident
from scripts.seed_data import seed_curated_data
db = SessionLocal()
try:
    if db.query(Incident).count() == 0:
        count = seed_curated_data(db)
        print(f'Auto-seeded {count} curated incidents.')
finally:
    db.close()
"
fi

MODE="${SERVICE_MODE:-both}"
API_HOST="${HOST:-0.0.0.0}"
API_PORT="${PORT:-8000}"
DASHBOARD_PORT="${STREAMLIT_PORT:-8501}"

case "$MODE" in
    api)
        exec uvicorn app:app --host "$API_HOST" --port "$API_PORT"
        ;;
    dashboard)
        exec streamlit run dashboard.py --server.headless=true --server.address="$API_HOST" --server.port="$DASHBOARD_PORT" < /dev/null
        ;;
    both)
        uvicorn app:app --host "$API_HOST" --port "$API_PORT" < /dev/null &
        API_PID=$!
        streamlit run dashboard.py --server.headless=true --server.address="$API_HOST" --server.port="$DASHBOARD_PORT" < /dev/null &
        UI_PID=$!

        trap 'kill -TERM "$API_PID" "$UI_PID" 2>/dev/null || true' INT TERM
        while kill -0 "$API_PID" 2>/dev/null && kill -0 "$UI_PID" 2>/dev/null; do
            sleep 1
        done
        kill -TERM "$API_PID" "$UI_PID" 2>/dev/null || true
        wait "$API_PID" "$UI_PID" 2>/dev/null || true
        ;;
    *)
        echo "Unsupported SERVICE_MODE: $MODE (expected api, dashboard, or both)" >&2
        exit 1
        ;;
esac
