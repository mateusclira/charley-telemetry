from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.aggregator import build_telemetry_store
from app.api import router as api_router
from app.config_db import load_config  # NEW
import os
from pathlib import Path


def create_app() -> FastAPI:
    app = FastAPI(
        title="Charley Telemetry & Control",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "PUT"],
        allow_headers=["*"],
    )

    # ---- Load telemetry ----
    log_path = os.getenv(
        "AGENT_CHARLEY_LOG_PATH",
        str(Path(__file__).parent.parent / "data" / "Agent-charley.ndjson"),
    )
    app.state.telemetry = build_telemetry_store(log_path)

    # ---- Load persistent config from JSON file ----
    app.state.config = load_config()
    app.state.last_config_update = 0  # for rate-limiter

    # ---- Routing ----
    app.include_router(api_router)

    dashboard_dist = Path(__file__).parent.parent / "frontend" / "dist"
    if dashboard_dist.exists():
        app.mount(
            "/dashboard",
            StaticFiles(directory=str(dashboard_dist), html=True),
            name="dashboard",
        )

        @app.get("/dashboard/", include_in_schema=False)
        async def dashboard_index():
            return FileResponse(dashboard_dist / "index.html")

    return app

app = create_app()