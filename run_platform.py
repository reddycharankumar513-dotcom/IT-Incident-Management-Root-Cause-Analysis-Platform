"""
Cross-platform launcher for running both the FastAPI backend and Streamlit dashboard.
Usage:
    python run_platform.py
"""
import argparse
import os
import signal
import subprocess
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.config import settings
from app.database import SessionLocal, init_db
from app.models.incident import Incident
from scripts.seed_data import seed_curated_data


def ensure_database_ready(seed_if_empty: bool = True) -> None:
    """Initializes database schema and optionally seeds curated demo incidents if empty."""
    init_db()
    if not seed_if_empty:
        return
    db = SessionLocal()
    try:
        if db.query(Incident).count() == 0:
            seeded = seed_curated_data(db)
            print(f"Seeded {seeded} curated demonstration incidents.")
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch FastAPI API and Streamlit Dashboard.")
    parser.add_argument("--api-host", default=settings.HOST, help="FastAPI bind host")
    parser.add_argument("--api-port", type=int, default=settings.PORT, help="FastAPI bind port")
    parser.add_argument("--dashboard-host", default=settings.HOST, help="Streamlit bind host")
    parser.add_argument("--dashboard-port", type=int, default=8501, help="Streamlit bind port")
    parser.add_argument("--no-seed", action="store_true", help="Skip auto-seeding an empty database")
    args = parser.parse_args()

    ensure_database_ready(seed_if_empty=not args.no_seed)

    api_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app:app",
        "--host",
        args.api_host,
        "--port",
        str(args.api_port),
    ]
    ui_cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        os.path.join(PROJECT_ROOT, "dashboard.py"),
        "--server.headless=true",
        f"--server.address={args.dashboard_host}",
        f"--server.port={args.dashboard_port}",
    ]

    print(f"Starting FastAPI backend at http://127.0.0.1:{args.api_port} (Docs: /docs)")
    print(f"Starting Streamlit dashboard at http://127.0.0.1:{args.dashboard_port}")

    api_proc = subprocess.Popen(api_cmd, cwd=PROJECT_ROOT, stdin=subprocess.DEVNULL)
    ui_proc = subprocess.Popen(ui_cmd, cwd=PROJECT_ROOT, stdin=subprocess.DEVNULL)

    def shutdown(*_args):
        for proc in (ui_proc, api_proc):
            if proc.poll() is None:
                proc.terminate()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, shutdown)

    try:
        while True:
            api_rc = api_proc.poll()
            ui_rc = ui_proc.poll()
            if api_rc is not None or ui_rc is not None:
                shutdown()
                return api_rc if api_rc is not None else (ui_rc or 0)
            time.sleep(0.5)
    finally:
        shutdown()
        for proc in (ui_proc, api_proc):
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
