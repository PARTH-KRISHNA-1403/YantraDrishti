"""Shift summary report and model information endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import Alert
from backend.app.schemas.report import ModelInfoResponse, ShiftSummaryResponse
from backend.app.services.llm_service import llm_service
from backend.app.services.model_service import model_service
from backend.app.services.telemetry_service import _alert_to_out, telemetry_service

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/reports/shift-summary", response_model=ShiftSummaryResponse)
def get_shift_summary(
    machine_ids: Optional[List[str]] = Query(default=None),
    db: Session = Depends(get_db),
) -> ShiftSummaryResponse:
    """Generate a structured shift inspection summary for selected or all machines."""
    fleet = telemetry_service.get_machine_list(db)
    if machine_ids:
        selected = [m for m in fleet.machines if m.machine_id in set(machine_ids)]
    else:
        selected = fleet.machines

    selected_ids = [m.machine_id for m in selected]
    active_alerts = (
        db.query(Alert)
        .filter(Alert.status == "active", Alert.machine_id.in_(selected_ids or [""]))
        .order_by(Alert.created_at.desc())
        .all()
    )

    alert_outs = [_alert_to_out(a) for a in active_alerts]
    ai_summary = llm_service.generate_shift_summary(
        {
            "is_simulated": True,
            "machines": [m.model_dump(mode="json") for m in selected],
            "active_alerts": [a.model_dump(mode="json") for a in alert_outs],
        }
    )

    return ShiftSummaryResponse(
        generated_at=datetime.now(timezone.utc),
        selected_machine_ids=selected_ids,
        machines=selected,
        active_alerts=alert_outs,
        ai_summary_available=ai_summary is not None,
        ai_summary=ai_summary,
        ai_status_message=(
            "AI shift summary generated from grounded telemetry."
            if ai_summary is not None
            else "AI assistant not configured; showing structured report only."
        ),
    )


@router.get("/models/info", response_model=ModelInfoResponse)
def get_models_info() -> ModelInfoResponse:
    """Return loaded model metadata and real measured evaluation metrics."""
    return ModelInfoResponse(
        models_loaded=model_service.models_loaded,
        status_message=model_service.status_message,
        dataset_info={
            "name": "CWRU Normal Baseline Prepared v2 Dataset",
            "source": "data/raw/cwru_normal_baseline_prepared-v2.csv",
            "synthetic_disclosure": (
                "Prepared CWRU baseline predictive-maintenance dataset."
            ),
        },
        failure_model_meta=model_service.failure_meta,
        anomaly_model_meta=model_service.anomaly_meta,
        evaluation_metrics=model_service.evaluation_report,
    )
