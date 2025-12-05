import sys
from pathlib import Path
import json
import time

# Ensure project root is importable
sys.path.append(str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


# ----------------------------
# Classification Analytics
# ----------------------------
def test_classification_analytics():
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
def test_memory_analytics():
    res = client.get("/analytics/memory")
    assert res.status_code == 200
    data = res.json()

    assert "cleanup_samples" in data
    assert "max_process_memory_mb" in data
    assert "avg_process_memory_mb" in data
    assert "ever_exceeded_half_limit" in data


# ----------------------------
# Config - Read
# ----------------------------
def test_config_read():
    res = client.get("/config")
    assert res.status_code == 200
    cfg = res.json()

    assert "sensitivity" in cfg
    assert "default_action" in cfg
    assert "deep_scan_enabled" in cfg
    assert "max_model_ms_warning" in cfg


# ----------------------------
# Config - Update (full)
# ----------------------------
def test_config_update_full():
    body = {
        "sensitivity": "HIGH",
        "default_action": "BLOCK",
        "deep_scan_enabled": False,
        "max_model_ms_warning": 123,
    }
    res = client.put("/config", json=body)
    assert res.status_code == 200

    cfg = res.json()
    for k, v in body.items():
        assert cfg[k] == v


# ----------------------------
# Config - Partial update
# ----------------------------
def test_config_update_partial():
    res = client.put("/config", json={"sensitivity": "LOW"})
    assert res.status_code == 200
    assert res.json()["sensitivity"] == "LOW"


# ----------------------------
# Config - Invalid ENUM
# ----------------------------
def test_config_invalid_enum():
    res = client.put("/config", json={"sensitivity": "ULTRA"})
    assert res.status_code == 422


# ----------------------------
# Config - Invalid type
# ----------------------------
def test_config_invalid_type():
    res = client.put("/config", json={"max_model_ms_warning": "abc"})
    assert res.status_code == 422


# ----------------------------
# Config - Invalid JSON (bad syntax)
# ----------------------------
def test_config_invalid_json_payload():
    # Simulate curl sending invalid JSON
    res = client.put("/config", data="{broken json")
    assert res.status_code in (400, 422)


# ----------------------------
# Config - Rate limit
# ----------------------------
def test_config_rate_limit_trigger():
    # First request should pass
    res1 = client.put("/config", json={"sensitivity": "MEDIUM"})
    assert res1.status_code == 200

    # Second request immediately afterwards should fail
    res2 = client.put("/config", json={"sensitivity": "HIGH"})
    assert res2.status_code == 429

    # Wait enough time so next tests aren't affected
    time.sleep(6)