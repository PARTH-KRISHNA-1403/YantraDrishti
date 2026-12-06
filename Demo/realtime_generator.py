"""Real-time raw sensor data generator with menu-driven & CLI scenario injection.

Generates raw physical sensor streams for M-101..M-105 and feeds them to:
1. The FastAPI pipeline via POST /api/machines/{machine_id}/ingest (default), OR
2. Local ML inference functions (--local mode).

Use the interactive menu (default) or CLI flags (--scenario, --count, --no-menu)
to inject abnormalities into a random subset of machines without printing raw sensor
tables to the terminal.
"""

from __future__ import annotations

import argparse
import math
import random
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

import httpx

from ml.train_anomaly_model import detect_anomaly
from ml.train_failure_model import predict_failure_risk

SCENARIO_OPTIONS = [
    ("1", "normal_baseline", "Normal baseline"),
    ("2", "gradual_temp_increase", "Gradual temperature increase"),
    ("3", "abnormal_torque_low_rpm", "Abnormal torque / low RPM"),
    ("4", "high_tool_wear", "High tool wear"),
    ("5", "combined_abnormal", "Combined abnormal scenario"),
]
VALID_SCENARIOS = {key for _, key, _ in SCENARIO_OPTIONS}


@dataclass
class MachineProfile:
    machine_id: str
    name: str
    product_type: str
    base_air_temp: float
    base_process_temp: float
    base_rpm: float
    base_torque: float
    base_wear: float


DEFAULT_PROFILES: List[MachineProfile] = [
    MachineProfile("M-101", "CNC Milling Unit A1", "M", 299.2, 309.2, 1530.0, 39.5, 40.0),
    MachineProfile("M-102", "SMT Pick-and-Place B2", "H", 298.8, 308.9, 1620.0, 34.0, 28.0),
    MachineProfile("M-103", "Reflow Conveyor Drive C1", "M", 300.0, 310.0, 1500.0, 41.0, 55.0),
    MachineProfile("M-104", "Precision Lathe D4", "L", 299.5, 309.6, 1510.0, 40.5, 60.0),
    MachineProfile("M-105", "Die-Bonding Press E2", "L", 299.8, 309.8, 1495.0, 42.0, 50.0),
]


class RealTimeSyntheticGenerator:
    """Stateful real-time raw sensor generator with dynamic per-machine scenarios."""

    def __init__(self, seed: int = 2026) -> None:
        self.rng = random.Random(seed)
        self.profiles = {p.machine_id: p for p in DEFAULT_PROFILES}
        self.machine_scenarios: Dict[str, str] = {
            mid: "normal_baseline" for mid in self.profiles
        }
        self.scenario_step: Dict[str, int] = {mid: 0 for mid in self.profiles}
        self.active_scenario: str = "normal_baseline"
        self.affected_machines: List[str] = []
        self.step = 0
        self._lock = threading.Lock()

    def apply_scenario(
        self,
        scenario: str,
        count: Optional[int] = None,
    ) -> List[str]:
        """Apply a scenario to a random subset of 1..5 machines (or reset all to normal)."""
        if scenario not in VALID_SCENARIOS:
            raise ValueError(f"Unknown scenario '{scenario}'. Valid: {sorted(VALID_SCENARIOS)}")

        with self._lock:
            self.active_scenario = scenario
            if scenario == "normal_baseline":
                for mid in self.profiles:
                    self.machine_scenarios[mid] = "normal_baseline"
                    self.scenario_step[mid] = 0
                self.affected_machines = []
                return []

            all_ids = list(self.profiles.keys())
            n = count if count is not None else self.rng.randint(1, len(all_ids))
            n = max(1, min(len(all_ids), n))
            selected = sorted(self.rng.sample(all_ids, n))

            for mid in all_ids:
                if mid in selected:
                    self.machine_scenarios[mid] = scenario
                    self.scenario_step[mid] = 0
                else:
                    self.machine_scenarios[mid] = "normal_baseline"
                    self.scenario_step[mid] = 0

            self.affected_machines = selected
            return selected

    def _generate_reading(self, p: MachineProfile, scenario: str, s_step: int, wave: float) -> dict:
        noise = lambda s: self.rng.uniform(-s, s)

        if scenario == "gradual_temp_increase":
            drift = min(4.8, 1.5 + s_step * 0.35)
            air = p.base_air_temp + drift + noise(0.25)
            proc = p.base_process_temp + drift * 0.85 + noise(0.25)
            rpm = p.base_rpm - drift * 18.0 + noise(20.0)
            torque = p.base_torque + drift * 1.4 + noise(1.5)
            wear = min(250.0, p.base_wear + s_step * 2.5)
            vib = 2.4 + drift * 0.3 + noise(0.2)
        elif scenario == "abnormal_torque_low_rpm":
            air = p.base_air_temp + 0.5 + noise(0.3)
            proc = p.base_process_temp + 0.6 + noise(0.3)
            rpm = 1210.0 + noise(25.0)
            torque = 72.5 + noise(2.5)
            wear = min(250.0, p.base_wear + 75.0 + s_step * 1.5)
            vib = 4.2 + noise(0.3)
        elif scenario == "high_tool_wear":
            wear = min(252.0, 222.0 + (s_step % 15) * 2.0 + noise(1.5))
            air = p.base_air_temp + 0.8 + noise(0.25)
            proc = p.base_process_temp + 0.8 + noise(0.25)
            rpm = p.base_rpm - 75.0 + noise(20.0)
            torque = p.base_torque + 10.5 + noise(2.0)
            vib = 3.4 + noise(0.25)
        elif scenario == "combined_abnormal":
            air = 304.2 + noise(0.3)
            proc = 313.6 + noise(0.2)
            rpm = 1195.0 + noise(20.0)
            torque = 74.0 + noise(2.0)
            wear = min(252.0, 240.0 + (s_step % 6) * 2.0)
            vib = 5.4 + noise(0.35)
        else:  # normal_baseline
            air = p.base_air_temp + 0.25 * wave + noise(0.25)
            proc = p.base_process_temp + 0.20 * wave + noise(0.20)
            rpm = p.base_rpm + 25.0 * wave + noise(20.0)
            torque = p.base_torque + 1.5 * wave + noise(1.5)
            wear = min(140.0, p.base_wear + (self.step % 40) * 0.8)
            vib = 1.35 + abs(0.2 * wave) + noise(0.15)

        return {
            "product_type": p.product_type,
            "air_temperature_k": round(max(290.0, min(315.0, air)), 2),
            "process_temperature_k": round(max(300.0, min(325.0, proc)), 2),
            "rotational_speed_rpm": round(max(1100.0, min(2900.0, rpm)), 1),
            "torque_nm": round(max(3.0, min(85.0, torque)), 2),
            "tool_wear_min": round(max(0.0, min(260.0, wear)), 1),
            "synthetic_vibration_mm_s": round(max(0.2, vib), 2),
        }

    def next_batch(self) -> Dict[str, dict]:
        """Generate one synchronized batch of raw readings for all 5 machines."""
        with self._lock:
            self.step += 1
            batch: Dict[str, dict] = {}
            wave = math.sin(self.step * 0.45)

            for mid, p in self.profiles.items():
                scenario = self.machine_scenarios.get(mid, "normal_baseline")
                self.scenario_step[mid] = self.scenario_step.get(mid, 0) + 1
                batch[mid] = self._generate_reading(p, scenario, self.scenario_step[mid], wave)

            return batch


def run_local_analysis(readings: dict) -> dict:
    """Run local ML models directly without the FastAPI server."""
    model_input = {
        "Type": readings["product_type"],
        "Air temperature [K]": readings["air_temperature_k"],
        "Process temperature [K]": readings["process_temperature_k"],
        "Rotational speed [rpm]": readings["rotational_speed_rpm"],
        "Torque [Nm]": readings["torque_nm"],
        "Tool wear [min]": readings["tool_wear_min"],
    }
    rf = predict_failure_risk(model_input)
    ad = detect_anomaly(model_input)
    return {
        "rf_risk": rf["failure_risk_score"],
        "risk_band": rf["risk_band"],
        "is_anomaly": ad["is_anomaly"],
        "anomaly_score": ad["anomaly_score"],
    }


def _stream_loop(
    gen: RealTimeSyntheticGenerator,
    api_url: str,
    interval_seconds: float,
    cycles: int,
    local_only: bool,
    stop_event: threading.Event,
) -> None:
    cycle = 0
    base = api_url.rstrip("/")

    with httpx.Client(timeout=10.0) as client:
        while not stop_event.is_set() and (cycles == 0 or cycle < cycles):
            cycle += 1
            batch = gen.next_batch()
            for machine_id, payload in batch.items():
                if stop_event.is_set():
                    break
                try:
                    if local_only:
                        run_local_analysis(payload)
                    else:
                        resp = client.post(
                            f"{base}/api/machines/{machine_id}/ingest",
                            json=payload,
                        )
                        resp.raise_for_status()
                except Exception:
                    # Keep streaming resilient if backend is restarting.
                    pass

            if cycles == 0 or cycle < cycles:
                stop_event.wait(interval_seconds)


def _interactive_menu(gen: RealTimeSyntheticGenerator, stop_event: threading.Event) -> None:
    label_map = {key: label for _, key, label in SCENARIO_OPTIONS}
    choice_map = {num: (key, label) for num, key, label in SCENARIO_OPTIONS}

    while not stop_event.is_set():
        affected = gen.affected_machines
        active_label = label_map.get(gen.active_scenario, gen.active_scenario)
        affected_str = ", ".join(affected) if affected else "None (all normal)"

        print("\n=== Sensor Scenario Injector (View live values on Frontend) ===")
        print(f"Active scenario : {active_label}")
        print(f"Affected machines: {affected_str}")
        print("Select scenario:")
        for num, _, label in SCENARIO_OPTIONS:
            print(f"  {num}. {label}")
        print("  q. Quit")

        try:
            choice = input("Enter choice [1-5, q]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            stop_event.set()
            break

        if choice in {"q", "quit", "exit"}:
            stop_event.set()
            break

        if choice not in choice_map:
            print("Invalid choice. Please enter 1-5 or q.")
            continue

        scenario_key, scenario_label = choice_map[choice]
        selected = gen.apply_scenario(scenario_key)
        if not selected:
            print("Reset all 5 machines to Normal baseline.")
        else:
            print(
                f"Injected '{scenario_label}' on {len(selected)} machine(s): {', '.join(selected)}"
            )


def stream_realtime(
    api_url: str = "http://127.0.0.1:8000",
    interval_seconds: float = 1.0,
    cycles: int = 0,
    local_only: bool = False,
    scenario: str = "normal_baseline",
    count: Optional[int] = None,
    interactive: bool = True,
) -> None:
    """Stream raw telemetry for all 5 machines with optional interactive scenario menu."""
    gen = RealTimeSyntheticGenerator()
    if scenario != "normal_baseline":
        selected = gen.apply_scenario(scenario, count=count)
        print(f"Initial scenario '{scenario}' active on: {', '.join(selected)}")

    stop_event = threading.Event()
    if interactive and cycles == 0:
        worker = threading.Thread(
            target=_stream_loop,
            args=(gen, api_url, interval_seconds, cycles, local_only, stop_event),
            daemon=True,
        )
        worker.start()
        try:
            _interactive_menu(gen, stop_event)
        finally:
            stop_event.set()
            worker.join(timeout=2.0)
    else:
        print(
            f"Streaming raw telemetry ({'local' if local_only else api_url}) "
            f"[scenario={scenario}]..."
        )
        _stream_loop(gen, api_url, interval_seconds, cycles, local_only, stop_event)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stream raw sensor telemetry for 5 machines with dynamic scenario injection."
    )
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="FastAPI base URL")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between cycles")
    parser.add_argument("--cycles", type=int, default=0, help="Number of cycles (0 = infinite)")
    parser.add_argument(
        "--local",
        action="store_true",
        help="Run ML models locally without calling the FastAPI server",
    )
    parser.add_argument(
        "--scenario",
        default="normal_baseline",
        choices=sorted(VALID_SCENARIOS),
        help="Initial scenario to inject",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Number of random machines (1-5) to affect when --scenario is not normal_baseline",
    )
    parser.add_argument(
        "--no-menu",
        action="store_true",
        help="Run headless without the interactive scenario menu",
    )
    args = parser.parse_args()
    stream_realtime(
        api_url=args.api_url,
        interval_seconds=args.interval,
        cycles=args.cycles,
        local_only=args.local,
        scenario=args.scenario,
        count=args.count,
        interactive=not args.no_menu,
    )


if __name__ == "__main__":
    main()
