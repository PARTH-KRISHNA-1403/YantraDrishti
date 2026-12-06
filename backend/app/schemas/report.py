"""Schemas for shift summary reports and model information."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from backend.app.schemas.alert import AlertOut
from backend.app.schemas.machine import MachineSummary


class ShiftSummaryResponse(BaseModel):
    """Shift inspection summary report."""

    generated_at: datetime
    is_simulated: bool = True
    disclaimer: str = "Simulated telemetry — not real Samsung equipment data."
    selected_machine_ids: List[str]
    machines: List[MachineSummary]
    active_alerts: List[AlertOut]
    ai_summary_available: bool = False
    ai_summary: Optional[str] = None
    ai_status_message: str = "AI assistant not configured; showing structured report only."


class ModelInfoResponse(BaseModel):
    """Model metadata and measured evaluation metrics."""

    models_loaded: bool
    status_message: str
    dataset_info: Dict[str, Any]
    failure_model_meta: Optional[Dict[str, Any]] = None
    anomaly_model_meta: Optional[Dict[str, Any]] = None
    evaluation_metrics: Optional[Dict[str, Any]] = None
