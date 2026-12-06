"""Grounded LLM service with deterministic non-LLM fallback and provider error handling."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import httpx

from backend.app.config import settings

SYSTEM_INSTRUCTION = """You are the YantraDrishti AI Operations Copilot, an industrial decision-support assistant.
Rules you MUST follow strictly:
1. Only use the supplied machine telemetry, model outputs, alerts, and maintenance notes.
2. Never invent sensor readings, failure probabilities, maintenance history, or fields not present in the context.
3. State clearly when data is missing or uncertain.
4. Distinguish ML model predictions (dataset-trained failure-risk estimates and Isolation Forest anomaly scores) from confirmed physical diagnoses.
5. Recommend human-reviewed inspection as the next step; never claim to autonomously control machines or guarantee breakdown prevention.
6. Never claim the data is from Samsung; this is a simulated telemetry prototype trained on public synthetic UCI AI4I 2020 data.
Keep your answer concise, structured, and directly grounded in the provided JSON context."""


class LLMService:
    """Provides grounded explanations using an optional LLM API or deterministic fallback."""

    def is_configured(self) -> bool:
        provider = settings.LLM_PROVIDER.lower()
        if provider == "openai" and settings.OPENAI_API_KEY.strip():
            return True
        if provider == "anthropic" and settings.ANTHROPIC_API_KEY.strip():
            return True
        return False

    def _call_openai(self, user_prompt: str) -> str:
        model = settings.LLM_MODEL.strip() or "gpt-4o-mini"
        headers = {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": SYSTEM_INSTRUCTION},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    def _call_anthropic(self, user_prompt: str) -> str:
        model = settings.LLM_MODEL.strip() or "claude-3-5-haiku-latest"
        headers = {
            "x-api-key": settings.ANTHROPIC_API_KEY.strip(),
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 600,
            "temperature": 0.2,
            "system": SYSTEM_INSTRUCTION,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            blocks = data.get("content", [])
            text_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
            return "\n".join(text_parts).strip()

    def _build_fallback_explanation(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> str:
        machines: List[Dict[str, Any]] = context.get("machines", [])
        alerts: List[Dict[str, Any]] = context.get("active_alerts", [])
        notes: List[Dict[str, Any]] = context.get("recent_maintenance_notes", [])
        focus_id: Optional[str] = context.get("focused_machine_id")

        if not machines:
            return (
                "No machine telemetry is currently available in the supplied context. "
                "Please verify the backend telemetry service and try again."
            )

        q_lower = question.lower()
        lines: List[str] = []

        if focus_id:
            target = next((m for m in machines if m["machine_id"] == focus_id), None)
            if target is None:
                return f"Machine '{focus_id}' was not found in the current simulated fleet."
            lines.append(
                f"Grounded summary for {target['machine_id']} ({target['name']}, "
                f"state={target['operating_state']}, scenario={target['scenario']}):"
            )
            r = target["latest_readings"]
            lines.append(
                f"- Latest simulated readings: Air Temp={r['air_temperature_k']} K, "
                f"Process Temp={r['process_temperature_k']} K, "
                f"Speed={r['rotational_speed_rpm']} rpm, Torque={r['torque_nm']} Nm, "
                f"Tool Wear={r['tool_wear_min']} min."
            )
            fc = target["failure_classifier"]
            ad = target["anomaly_detector"]
            if fc.get("models_loaded"):
                lines.append(
                    f"- Random Forest failure-risk estimate: {fc['failure_risk_score']} "
                    f"({fc['risk_band']} risk, predicted class={fc['predicted_class']})."
                )
            else:
                lines.append(f"- Random Forest status: {fc.get('status_message')}")
            if ad.get("models_loaded"):
                lines.append(
                    f"- Isolation Forest anomaly detector: is_anomaly={ad['is_anomaly']}, "
                    f"score={ad['anomaly_score']} (values < 0.0 indicate anomalous conditions)."
                )
        elif "alert" in q_lower:
            lines.append(f"Active alerts summary ({len(alerts)} active):")
            if not alerts:
                lines.append("- There are currently no active alerts.")
            for a in alerts[:5]:
                lines.append(
                    f"- [{a['severity'].upper()}] {a['machine_id']}: {a['message']}"
                )
        else:
            flagged = [m for m in machines if m["operating_state"] != "normal"]
            lines.append(
                f"Fleet status ({len(machines)} simulated machines; "
                f"{len(flagged)} requiring attention, {len(alerts)} active alerts):"
            )
            for m in (flagged or machines):
                fc = m["failure_classifier"]
                ad = m["anomaly_detector"]
                lines.append(
                    f"- {m['machine_id']} ({m['operating_state']}): "
                    f"RF risk={fc.get('failure_risk_score')} ({fc.get('risk_band')}), "
                    f"Anomaly={ad.get('is_anomaly')} (score={ad.get('anomaly_score')})."
                )

        if notes:
            lines.append(
                f"Recent maintenance notes ({len(notes)}): "
                + "; ".join(f"{n['machine_id']} ({n['author']}): {n['note']}" for n in notes[:3])
            )

        lines.append(
            "Next step: Schedule a human-reviewed inspection for any warning/critical machine. "
            "Note: These are model estimates on simulated telemetry, not confirmed physical diagnoses."
        )
        return "\n".join(lines)

    def explain(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate a grounded explanation via LLM or fall back deterministically."""
        provider = settings.LLM_PROVIDER.lower()
        if not self.is_configured():
            return {
                "answer": self._build_fallback_explanation(question, context),
                "used_llm": False,
                "fallback_mode": True,
                "provider": "none",
                "status_message": "AI assistant not configured (no LLM API key); showing grounded non-LLM fallback.",
            }

        prompt = (
            f"Operator question: {question}\n\n"
            f"Supplied application context (JSON):\n{json.dumps(context, indent=2)}"
        )

        try:
            if provider == "openai":
                answer = self._call_openai(prompt)
            elif provider == "anthropic":
                answer = self._call_anthropic(prompt)
            else:
                return {
                    "answer": self._build_fallback_explanation(question, context),
                    "used_llm": False,
                    "fallback_mode": True,
                    "provider": provider,
                    "status_message": f"Unsupported LLM_PROVIDER '{provider}'; showing grounded fallback.",
                }

            return {
                "answer": answer,
                "used_llm": True,
                "fallback_mode": False,
                "provider": provider,
                "status_message": f"Generated via {provider} using grounded application context.",
            }
        except Exception as exc:
            return {
                "answer": self._build_fallback_explanation(question, context),
                "used_llm": False,
                "fallback_mode": True,
                "provider": provider,
                "status_message": f"LLM provider error ({exc.__class__.__name__}); fell back to grounded deterministic explanation.",
            }

    def generate_shift_summary(self, context: Dict[str, Any]) -> Optional[str]:
        """Generate an optional AI shift summary only when an LLM is configured."""
        if not self.is_configured():
            return None
        res = self.explain(
            "Provide a concise 3-5 bullet shift inspection summary covering machine states, elevated risks, and active alerts.",
            context,
        )
        return res["answer"] if res["used_llm"] else None


llm_service = LLMService()
