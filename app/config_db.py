import json
from pathlib import Path
from app.models import GlobalConfig

CONFIG_PATH = Path("config/config.json")


def load_config() -> GlobalConfig:
    """
    Load config from disk or create default one on first run.
    """
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text())
            return GlobalConfig(**data)
        except Exception:
            pass  # corrupted file → fall back to defaults

    cfg = GlobalConfig.default()
    save_config(cfg)
    return cfg


def save_config(cfg: GlobalConfig):
    """
    Save config to disk in pretty JSON format.
    """
    CONFIG_PATH.parent.mkdir(exist_ok=True)
    CONFIG_PATH.write_text(cfg.model_dump_json(indent=2))