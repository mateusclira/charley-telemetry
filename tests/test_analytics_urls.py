# tests/test_url_analytics.py
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_url_analytics_basic():
    res = client.get("/analytics/urls")
    assert res.status_code == 200

    data = res.json()
    assert isinstance(data, list)

    for entry in data:
        assert "url" in entry
        assert "total" in entry
        assert "blocks" in entry
        assert "avg_ms" in entry
        assert isinstance(entry["total"], int)
        assert isinstance(entry["blocks"], int)