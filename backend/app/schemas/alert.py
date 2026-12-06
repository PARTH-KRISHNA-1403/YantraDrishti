"""Schemas for persisted alerts and maintenance notes."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AlertOut(BaseModel):
    """Serialized alert record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_id: str
    created_at: datetime
    severity: Literal["warning", "critical"]
    title: str
    message: str
    status: Literal["active", "reviewed", "resolved"]
    triggering_readings: Dict[str, Any]
    failure_risk_score: Optional[float] = None
    risk_band: Optional[str] = None
    is_anomaly: bool
    anomaly_score: Optional[float] = None
    reviewed_at: Optional[datetime] = None
    resolution_note: Optional[str] = None


class AlertUpdateRequest(BaseModel):
    """Update review or resolution state of an alert."""

    status: Literal["active", "reviewed", "resolved"]
    resolution_note: Optional[str] = Field(default=None, max_length=1000)


class MaintenanceNoteCreate(BaseModel):
    """Create a new maintenance note."""

    machine_id: str = Field(..., min_length=1, max_length=32)
    alert_id: Optional[int] = None
    author: str = Field(default="Operator", min_length=1, max_length=64)
    note: str = Field(..., min_length=1, max_length=2000)


class MaintenanceNoteOut(BaseModel):
    """Serialized maintenance note."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_id: str
    alert_id: Optional[int] = None
    author: str
    note: str
    created_at: datetime
