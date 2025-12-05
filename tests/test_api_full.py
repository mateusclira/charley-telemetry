import sys
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure project root in import path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import create_app
import app.config_db as config_store


@pytest.fixture
def isolated_app(tmp_path, monkeypatch):
    """
    Creates a fresh FastAPI app with config.json redirected to a temp folder.
    Ensures test isolation.
    """
    # Point config_store.CONFIG_PATH to a temp location
    fake_config = tmp_path / "config.json"
    monkeypatch.setattr(config_store, "CONFIG_PATH", fake_config)

    # Create clean app instance
    app = create_app()
    client = TestClient(app)
    return client, fake_config


# ----------------------------
# Classification Analytics
# ----------------------------
def test_classification_analytics(isolated_app):
    client, _ = isolated_app

    res = client.get("/analytics/classification")
    assert res.status_code == 200

    data = res.json()
    assert "total_classifications" in data
    assert "count_by_label" in data
    assert "count_by_source" in data
    assert "avg_model_ms" in data
    assert "top_blocked_urls" in data


# ----------------------------
# Memory Analytics
# ----------------------------
def test_memory_analytics(isolated_app):
    client, _ = isolated_app

    res = client.get("/analytics/memory")
    assert res.status_code == 200

    data = res.json()
    assert "cleanup_samples" in data
    assert "max_process_memory_mb" in data
    assert "avg_process_memory_mb" in data
    assert "ever_exceeded_half_limit" in data


# ----------------------------
# Config Read Loads File
# ----------------------------
def test_config_read_defaults_when_missing(isolated_app):
    client, config_path = isolated_app

    res = client.get("/config")
    assert res.status_code == 200
    cfg = res.json()

    assert cfg["sensitivity"] == "MEDIUM"
    assert config_path.exists()


# ----------------------------
# Config Write Persists to Disk
# ----------------------------
def test_config_write_persists(isolated_app):
    client, config_path = isolated_app

    body = {
        "sensitivity": "HIGH",
        "default_action": "BLOCK",
        "deep_scan_enabled": False,
        "max_model_ms_warning": 123,
    }

    res = client.put("/config", json=body)
    assert res.status_code == 200
    returned = res.json()

    for k, v in body.items():
        assert returned[k] == v

    # File must exist
    assert config_path.exists()

    # File content must match
    saved = json.loads(config_path.read_text())
    for k, v in body.items():
        assert saved[k] == v


# ----------------------------
# Partial Update
# ----------------------------
def test_config_partial_update(isolated_app):
    client, config_path = isolated_app

    # First update
    client.put("/config", json={"sensitivity": "LOW"})

    saved = json.loads(config_path.read_text())
    assert saved["sensitivity"] == "LOW"


# ----------------------------
# Config Invalid ENUM
# ----------------------------
def test_config_invalid_enum(isolated_app):
    client, _ = isolated_app
    res = client.put("/config", json={"sensitivity": "ULTRA"})
    assert res.status_code == 422


# ----------------------------
# Invalid Type
# ----------------------------
def test_config_invalid_type(isolated_app):
    client, _ = isolated_app
    res = client.put("/config", json={"max_model_ms_warning": "NOPE"})
    assert res.status_code == 422


# ----------------------------
# Invalid JSON Format
# ----------------------------
def test_config_invalid_json_payload(isolated_app):
    client, _ = isolated_app
    res = client.put("/config", data="{ broken json")
    assert res.status_code in (400, 422)


# ----------------------------
# Rate Limit Works
# ----------------------------
def test_config_rate_limit(isolated_app):
    client, _ = isolated_app

    # Should pass
    res1 = client.put("/config", json={"sensitivity": "MEDIUM"})
    assert res1.status_code == 200

    # Immediate second call should be blocked
    res2 = client.put("/config", json={"sensitivity": "HIGH"})
    assert res2.status_code == 429

    # Wait so other tests don't get poisoned
    time.sleep(6)