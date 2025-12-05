# app/config.py
from __future__ import annotations

from app.models import GlobalConfig, GlobalConfigUpdate


def apply_config_update(current: GlobalConfig, update: GlobalConfigUpdate) -> GlobalConfig:
    """Merge a partial update into the current config and return a new instance."""
    data = current.model_dump()

    if update.sensitivity is not None:
        data["sensitivity"] = update.sensitivity
    if update.default_action is not None:
        data["default_action"] = update.default_action
    if update.deep_scan_enabled is not None:
        data["deep_scan_enabled"] = update.deep_scan_enabled
    if update.max_model_ms_warning is not None:
        data["max_model_ms_warning"] = update.max_model_ms_warning

    return GlobalConfig(**data)