from __future__ import annotations

from fastapi import APIRouter, Request, HTTPException, status

from app.aggregator import TelemetryStore
from app.config import apply_config_update
from app.config_db import save_config
from app.models import (
    ClassificationSummary,
    MemorySummary,
    GlobalConfig,
    GlobalConfigUpdate,
)

router = APIRouter()


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def _get_telemetry_store(request: Request) -> TelemetryStore:
    store = getattr(request.app.state, "telemetry", None)
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Telemetry store not initialized",
        )
    return store


def _get_config(request: Request) -> GlobalConfig:
    cfg = getattr(request.app.state, "config", None)
    if cfg is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Config not initialized",
        )
    return cfg


# -------------------------------------------------------------------
# Analytics Routes
# -------------------------------------------------------------------

@router.get("/analytics/classification", response_model=ClassificationSummary)
async def get_classification_analytics(request: Request) -> ClassificationSummary:
    store = _get_telemetry_store(request)
    return store.classification_summary


@router.get("/analytics/memory", response_model=MemorySummary)
async def get_memory_analytics(request: Request) -> MemorySummary:
    store = _get_telemetry_store(request)
    return store.memory_summary

@router.get("/analytics/classification/buckets")
async def get_classification_buckets(request: Request, granularity: str = "minute"):
    store = _get_telemetry_store(request)
    try:
        buckets = store.classification_buckets(granularity)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid granularity")
    return {"granularity": granularity, "buckets": buckets}

@router.get("/analytics/buckets/{granularity}")
async def get_buckets_path_style(request: Request, granularity: str):
    store = _get_telemetry_store(request)
    try:
        buckets = store.classification_buckets(granularity)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid granularity")
    return {"granularity": granularity, "buckets": buckets}

@router.get("/analytics/urls")
async def analytics_urls(request: Request):
    store = _get_telemetry_store(request)
    return store.url_breakdown()

# -------------------------------------------------------------------
# Config Routes
# -------------------------------------------------------------------

@router.get("/config", response_model=GlobalConfig)
async def get_config(request: Request) -> GlobalConfig:
    return _get_config(request)


@router.put("/config", response_model=GlobalConfig)
async def update_config(
    request: Request,
    update: GlobalConfigUpdate,
) -> GlobalConfig:

    # ------------------------------
    # Rate limiter
    # ------------------------------
    import time
    now = time.time()
    last = getattr(request.app.state, "last_config_update", 0)

    # 6 sec min interval = ~10/min
    if now - last < 6:
        raise HTTPException(
            status_code=429,
            detail="Too many config updates. Slow down."
        )

    request.app.state.last_config_update = now

    # ------------------------------
    # Config update + persistence
    # ------------------------------
    current_cfg = _get_config(request)
    new_cfg = apply_config_update(current_cfg, update)

    # Persist to disk
    save_config(new_cfg)

    # Update app state (in-memory copy)
    request.app.state.config = new_cfg

    return new_cfg