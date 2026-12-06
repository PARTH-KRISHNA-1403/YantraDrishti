"""Schemas for the grounded AI Operations Copilot."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class CopilotExplainRequest(BaseModel):
    """Operator question for the AI Operations Copilot."""

    question: str = Field(..., min_length=2, max_length=1000)
    machine_id: Optional[str] = Field(default=None, max_length=32)


class CopilotExplainResponse(BaseModel):
    """Grounded explanation from LLM or deterministic fallback."""

    question: str
    machine_id: Optional[str] = None
    answer: str
    used_llm: bool
    fallback_mode: bool
    provider: str
    status_message: str
    grounded_machine_ids: List[str]
    disclaimer: str = (
        "Decision-support explanation based only on simulated telemetry and "
        "CWRU-trained model outputs; not a confirmed physical diagnosis."
    )
