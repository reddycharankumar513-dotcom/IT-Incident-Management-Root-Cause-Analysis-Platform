import os
import tempfile
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from app.config import Settings

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_cors_origins_parsing():
    s1 = Settings(CORS_ORIGINS="https://app.example.com, https://admin.example.com")
    assert s1.get_cors_origins() == ["https://app.example.com", "https://admin.example.com"]

    s2 = Settings(CORS_ORIGINS="*")
    assert s2.get_cors_origins() == ["*"]


def test_vercel_serverless_defaults(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("AUTO_SEED", raising=False)

    s = Settings()
    assert tempfile.gettempdir().replace("\\", "/") in s.DATABASE_URL
    assert s.AUTO_SEED is True


def test_vercel_entrypoint_serves_root_and_docs():
    import importlib
    import tomllib

    with open(os.path.join(PROJECT_ROOT, "pyproject.toml"), "rb") as f:
        config = tomllib.load(f)
    entrypoint = config["tool"]["vercel"]["entrypoint"]
    assert ":" in entrypoint and "/" not in entrypoint and ".py" not in entrypoint
    module_name, attr_name = entrypoint.split(":", 1)
    mod = importlib.import_module(module_name)
    vercel_app = getattr(mod, attr_name)

    with TestClient(vercel_app) as test_client:
        root_res = test_client.get("/")
        assert root_res.status_code == 200
        assert root_res.json()["version"] == "2.0.0"

        docs_res = test_client.get("/docs")
        assert docs_res.status_code == 200


def test_health_endpoint_checks_database(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["app_name"]


def test_dashboard_renders_all_views():
    dashboard_path = os.path.join(PROJECT_ROOT, "dashboard.py")
    at = AppTest.from_file(dashboard_path, default_timeout=45).run()
    assert not at.exception
    assert len(at.metric) == 5

    for tab_label in [
        "📋 Incident Explorer & RCA",
        "➕ Log New Incident",
        "⚙️ Database Admin",
    ]:
        at.sidebar.radio[0].set_value(tab_label).run()
        assert not at.exception
