import json
import os
from pathlib import Path
import sys
import time

# Ensure project root is importable
sys.path.append(str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from main import app
from app.config_db import CONFIG_PATH


client = TestClient(app)


def test_config_file_created_on_start():
    """Ensure config.json is created automatically at startup."""
    assert CONFIG_PATH.exists(), "config.json should exist after app starts"

    data = json.loads(CONFIG_PATH.read_text())
    # Default config values
    assert "sensitivity" in data
    assert "default_action" in data
    assert "deep_scan_enabled" in data
    assert "max_model_ms_warning" in data


def test_config_file_updated_after_put():
    """Ensure a PUT /config actually writes new content to disk."""

    # Ensure rate-limit does not interfere
    time.sleep(6)

    # Update config
    body = {
        "sensitivity": "HIGH",
        "default_action": "BLOCK",
        "deep_scan_enabled": False,
        "max_model_ms_warning": 777,
    }
    res = client.put("/config", json=body)
    assert res.status_code == 200

    # Verify the file now contains the updated values
    on_disk = json.loads(CONFIG_PATH.read_text())

    for key, val in body.items():
        assert on_disk[key] == val


def test_config_partial_write_persists():
    """Ensure partial updates also change the file correctly."""

    # Avoid rate limit
    time.sleep(6)

    res = client.put("/config", json={"deep_scan_enabled": True})
    assert res.status_code == 200

    on_disk = json.loads(CONFIG_PATH.read_text())
    assert on_disk["deep_scan_enabled"] is True


def test_config_persistence_across_app_state():
    """
    Ensure that:
    - PUT updates in memory
    - config.json matches memory
    """

    # Avoid rate limit
    time.sleep(6)

    new_value = {"max_model_ms_warning": 999}
    client.put("/config", json=new_value)

    # Read API
    cfg_api = client.get("/config").json()

    # Read disk
    cfg_disk = json.loads(CONFIG_PATH.read_text())

    assert cfg_api["max_model_ms_warning"] == 999
    assert cfg_disk["max_model_ms_warning"] == 999