"""FastAPI application entrypoint for YantraDrishti — AI-Powered Factory Equipment Monitor."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import alerts, copilot, machines, predictions, reports
from backend.app.config import settings
from backend.app.db.database import SessionLocal, init_db
from backend.app.services.model_service import model_service
from backend.app.services.telemetry_service import telemetry_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite, load ML models once, and seed simulated telemetry."""
    init_db()
    model_service.load()
    db = SessionLocal()
    try:
        telemetry_service.initialize(db=db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "YantraDrishti predictive-maintenance and factory equipment monitoring API "
        "powered by Random Forest and Isolation Forest models."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(machines.router)
app.include_router(predictions.router)
app.include_router(alerts.router)
app.include_router(copilot.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["health"])
def health_check() -> dict:
    """Backend health and model-readiness check."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "models_loaded": model_service.models_loaded,
        "models_status": model_service.status_message,
        "telemetry_simulated": True,
    }
