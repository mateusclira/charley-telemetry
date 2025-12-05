# app/api.py
from __future__ import annotations

from fastapi import APIRouter, Request, HTTPException, status

from app.aggregator import TelemetryStore
from app.config import apply_config_update
from app.models import (
    ClassificationSummary,
    MemorySummary,
    GlobalConfig,
    GlobalConfigUpdate,
)

router = APIRouter()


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


@router.get("/analytics/classification", response_model=ClassificationSummary)
async def get_classification_analytics(request: Request) -> ClassificationSummary:
    store = _get_telemetry_store(request)
    return store.classification_summary


@router.get("/analytics/memory", response_model=MemorySummary)
async def get_memory_analytics(request: Request) -> MemorySummary:
    store = _get_telemetry_store(request)
    return store.memory_summary


@router.get("/config", response_model=GlobalConfig)
async def get_config(request: Request) -> GlobalConfig:
    return _get_config(request)


@router.put("/config", response_model=GlobalConfig)
async def update_config(
    request: Request,
    update: GlobalConfigUpdate,
) -> GlobalConfig:

    # Simple rate limiter (10 updates/minute)
    import time
    now = time.time()
    last = getattr(request.app.state, "last_config_update", 0)
    if now - last < 6:  # 6 seconds → max 10 per minute
        raise HTTPException(
            status_code=429,
            detail="Too many config updates. Slow down."
        )
    request.app.state.last_config_update = now