import os
from streamlit.testing.v1 import AppTest
from app.config import Settings

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_cors_origins_parsing():
    s1 = Settings(CORS_ORIGINS="https://app.example.com, https://admin.example.com")
    assert s1.get_cors_origins() == ["https://app.example.com", "https://admin.example.com"]

    s2 = Settings(CORS_ORIGINS="*")
    assert s2.get_cors_origins() == ["*"]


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
