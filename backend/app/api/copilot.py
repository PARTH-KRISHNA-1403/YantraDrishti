"""Grounded AI Operations Copilot endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import Alert, MaintenanceNote
from backend.app.schemas.copilot import CopilotExplainRequest, CopilotExplainResponse
from backend.app.services.llm_service import llm_service
from backend.app.services.telemetry_service import _alert_to_out, telemetry_service

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


@router.post("/explain", response_model=CopilotExplainResponse)
def explain_operations(
    payload: CopilotExplainRequest,
    db: Session = Depends(get_db),
) -> CopilotExplainResponse:
    """Answer an operator question strictly grounded in current telemetry, alerts, and notes."""
    fleet = telemetry_service.get_machine_list(db)

    if payload.machine_id:
        matches = [m for m in fleet.machines if m.machine_id == payload.machine_id]
        if not matches:
            raise HTTPException(
                status_code=404,
                detail=f"Machine '{payload.machine_id}' not found.",
            )
        selected_machines = matches
    else:
        selected_machines = fleet.machines

    alerts_query = db.query(Alert).filter(Alert.status == "active")
    notes_query = db.query(MaintenanceNote)
    if payload.machine_id:
        alerts_query = alerts_query.filter(Alert.machine_id == payload.machine_id)
        notes_query = notes_query.filter(MaintenanceNote.machine_id == payload.machine_id)

    active_alerts = alerts_query.order_by(Alert.created_at.desc()).limit(10).all()
    recent_notes = notes_query.order_by(MaintenanceNote.created_at.desc()).limit(10).all()

    context = {
        "is_simulated": True,
        "focused_machine_id": payload.machine_id,
        "machines": [m.model_dump(mode="json") for m in selected_machines],
        "active_alerts": [_alert_to_out(a).model_dump(mode="json") for a in active_alerts],
        "recent_maintenance_notes": [
            {
                "id": n.id,
                "machine_id": n.machine_id,
                "author": n.author,
                "note": n.note,
                "created_at": n.created_at.isoformat(),
            }
            for n in recent_notes
        ],
    }

    result = llm_service.explain(payload.question, context)
    return CopilotExplainResponse(
        question=payload.question,
        machine_id=payload.machine_id,
        answer=result["answer"],
        used_llm=result["used_llm"],
        fallback_mode=result["fallback_mode"],
        provider=result["provider"],
        status_message=result["status_message"],
        grounded_machine_ids=[m.machine_id for m in selected_machines],
    )
