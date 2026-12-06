import { useEffect, useMemo, useState } from "react";
import {
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
  type ChartOptions,
} from "chart.js";
import { Line } from "react-chartjs-2";
import { Sliders, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type {
  MachineDetailResponse,
  MachineSummary,
  PredictionResponse,
  SensorReadingsInput,
} from "../types/api";
import {
  AlertSeverityBadge,
  AlertStatusBadge,
  OperatingStateBadge,
  RiskBandBadge,
} from "../components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/StateFeedback";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

function cssVar(name: string, fallback: string): string {
  if (typeof window === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

interface MachinesPageProps {
  machines: MachineSummary[];
  selectedMachineId: string;
  lastUpdated: string;
  onSelectMachine: (id: string) => void;
}

export function MachinesPage({
  machines,
  selectedMachineId,
  lastUpdated,
  onSelectMachine,
}: MachinesPageProps) {
  const [detail, setDetail] = useState<MachineDetailResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Manual prediction sandbox state (empty by default)
  const [sandboxInput, setSandboxInput] = useState<{
    product_type: "" | "L" | "M" | "H";
    air_temperature_k: string;
    process_temperature_k: string;
    rotational_speed_rpm: string;
    torque_nm: string;
    tool_wear_min: string;
  }>({
    product_type: "",
    air_temperature_k: "",
    process_temperature_k: "",
    rotational_speed_rpm: "",
    torque_nm: "",
    tool_wear_min: "",
  });
  const [sandboxResult, setSandboxResult] = useState<PredictionResponse | null>(null);
  const [sandboxError, setSandboxError] = useState<string | null>(null);
  const [sandboxLoading, setSandboxLoading] = useState(false);

  const loadDetail = async (id: string, silent = false) => {
    if (!id) return;
    if (!silent) {
      setLoading(true);
      setError(null);
    }
    try {
      const res = await api.getMachineDetail(id);
      setDetail(res);
    } catch (err) {
      if (!silent) {
        setError(err instanceof Error ? err.message : "Failed to load machine detail");
      }
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    if (selectedMachineId) {
      loadDetail(selectedMachineId, false);
    }
  }, [selectedMachineId]);

  useEffect(() => {
    if (selectedMachineId && lastUpdated) {
      loadDetail(selectedMachineId, true);
    }
  }, [lastUpdated, selectedMachineId]);

  const handleSandboxPredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (
      !sandboxInput.product_type ||
      sandboxInput.air_temperature_k.trim() === "" ||
      sandboxInput.process_temperature_k.trim() === "" ||
      sandboxInput.rotational_speed_rpm.trim() === "" ||
      sandboxInput.torque_nm.trim() === "" ||
      sandboxInput.tool_wear_min.trim() === ""
    ) {
      setSandboxError("Please enter values for all sensor fields before predicting.");
      return;
    }

    const payload: SensorReadingsInput = {
      product_type: sandboxInput.product_type,
      air_temperature_k: Number(sandboxInput.air_temperature_k),
      process_temperature_k: Number(sandboxInput.process_temperature_k),
      rotational_speed_rpm: Number(sandboxInput.rotational_speed_rpm),
      torque_nm: Number(sandboxInput.torque_nm),
      tool_wear_min: Number(sandboxInput.tool_wear_min),
    };

    setSandboxLoading(true);
    setSandboxError(null);
    try {
      const res = await api.predict(payload);
      setSandboxResult(res);
    } catch (err) {
      setSandboxError(err instanceof Error ? err.message : "Prediction request failed");
    } finally {
      setSandboxLoading(false);
    }
  };

  if (machines.length === 0) {
    return (
      <EmptyState
        title="No machines available"
        description="Connect the backend to view live machine telemetry."
      />
    );
  }

  const chartLabels = useMemo(
    () =>
      detail?.recent_history.map((pt) =>
        new Date(pt.timestamp).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        })
      ) ?? [],
    [detail]
  );

  const c1 = cssVar("--chart-1", "#14b8a6");
  const c2 = cssVar("--chart-2", "#3b82f6");
  const c3 = cssVar("--chart-3", "#f59e0b");
  const gridColor = cssVar("--chart-grid", "rgba(148, 163, 184, 0.15)");
  const textColor = cssVar("--chart-text", "#94a3b8");

  const tempWearChartData = useMemo(
    () => ({
      labels: chartLabels,
      datasets: [
        {
          label: "Air Temp [K]",
          data: detail?.recent_history.map((pt) => pt.readings.air_temperature_k) ?? [],
          borderColor: c1,
          backgroundColor: c1,
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
        {
          label: "Process Temp [K]",
          data: detail?.recent_history.map((pt) => pt.readings.process_temperature_k) ?? [],
          borderColor: c2,
          backgroundColor: c2,
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
        {
          label: "Tool Wear [min]",
          data: detail?.recent_history.map((pt) => pt.readings.tool_wear_min) ?? [],
          borderColor: c3,
          backgroundColor: c3,
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
      ],
    }),
    [chartLabels, detail, c1, c2, c3]
  );

  const speedTorqueChartData = useMemo(
    () => ({
      labels: chartLabels,
      datasets: [
        {
          label: "Speed [rpm]",
          data: detail?.recent_history.map((pt) => pt.readings.rotational_speed_rpm) ?? [],
          borderColor: c1,
          backgroundColor: c1,
          yAxisID: "y",
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
        {
          label: "Torque [Nm]",
          data: detail?.recent_history.map((pt) => pt.readings.torque_nm) ?? [],
          borderColor: c2,
          backgroundColor: c2,
          yAxisID: "y1",
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
        {
          label: "RF Risk [%]",
          data:
            detail?.recent_history.map((pt) =>
              pt.failure_risk_score !== null ? Number((pt.failure_risk_score * 100).toFixed(1)) : 0
            ) ?? [],
          borderColor: c3,
          backgroundColor: c3,
          yAxisID: "y1",
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
      ],
    }),
    [chartLabels, detail, c1, c2, c3]
  );

  const baseChartOptions: ChartOptions<"line"> = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 220, easing: "easeOutQuart" },
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { labels: { color: textColor, boxWidth: 12, font: { size: 11 } } },
        tooltip: { mode: "index", intersect: false },
      },
      scales: {
        x: { grid: { color: gridColor }, ticks: { color: textColor, maxTicksLimit: 7, font: { size: 10 } } },
        y: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 10 } } },
      },
    }),
    [gridColor, textColor]
  );

  const dualAxisOptions: ChartOptions<"line"> = useMemo(
    () => ({
      ...baseChartOptions,
      scales: {
        x: { grid: { color: gridColor }, ticks: { color: textColor, maxTicksLimit: 7, font: { size: 10 } } },
        y: { position: "left", grid: { color: gridColor }, ticks: { color: textColor, font: { size: 10 } } },
        y1: { position: "right", grid: { drawOnChartArea: false }, ticks: { color: textColor, font: { size: 10 } } },
      },
    }),
    [baseChartOptions, gridColor, textColor]
  );

  return (
    <div className="space-y-6">
      {/* Machine Selector Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {machines.map((m) => {
          const active = m.machine_id === selectedMachineId;
          return (
            <button
              key={m.machine_id}
              onClick={() => onSelectMachine(m.machine_id)}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium transition ${
                active
                  ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-ink)]"
                  : "border-[var(--border)] bg-[var(--surface-raised)] text-[var(--text)] hover:border-[var(--accent)]"
              }`}
            >
              <span className="font-mono font-bold">{m.machine_id}</span>
              <span className="hidden sm:inline text-slate-400">{m.name}</span>
              <OperatingStateBadge state={m.operating_state} />
            </button>
          );
        })}
      </div>

      {loading && !detail && <LoadingState label="Loading machine telemetry..." />}
      {error && <ErrorState message={error} onRetry={() => loadDetail(selectedMachineId)} />}

      {detail && (
        <div className="space-y-6">
          {/* Machine Header */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/75 p-4">
            <div>
              <div className="flex items-center gap-2.5">
                <h1 className="text-lg font-semibold text-slate-100">
                  {detail.machine.machine_id} — {detail.machine.name}
                </h1>
                <OperatingStateBadge state={detail.machine.operating_state} />
              </div>
              <p className="mt-1 text-xs text-slate-400">
                {detail.machine.machine_type} · Product Variant:{" "}
                <span className="font-mono text-slate-200">
                  {detail.machine.product_type}
                </span>
              </p>
            </div>
          </div>

          {/* Model Outputs + Current Readings */}
          <div className="grid gap-4 lg:grid-cols-3">
            {/* Random Forest Card */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Random Forest Failure-Risk Estimate
                </h2>
                <RiskBandBadge band={detail.machine.failure_classifier.risk_band} />
              </div>
              <div className="mt-3 font-mono text-3xl font-bold text-slate-100">
                {detail.machine.failure_classifier.models_loaded &&
                detail.machine.failure_classifier.failure_risk_score !== null
                  ? `${(detail.machine.failure_classifier.failure_risk_score * 100).toFixed(1)}%`
                  : "Model not trained"}
              </div>
              <p className="mt-2 text-xs text-slate-400">
                {detail.machine.failure_classifier.estimate_label}. Predicted class:{" "}
                <span className="font-mono text-slate-200">
                  {detail.machine.failure_classifier.predicted_class ?? "N/A"}
                </span>
                .
              </p>
            </div>

            {/* Isolation Forest Card */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Isolation Forest Anomaly Detector
                </h2>
                <span
                  className={`rounded border px-2 py-0.5 text-xs font-semibold uppercase ${
                    detail.machine.anomaly_detector.is_anomaly
                      ? "border-rose-500/30 bg-rose-500/15 text-rose-300"
                      : "border-emerald-500/30 bg-emerald-500/15 text-emerald-300"
                  }`}
                >
                  {detail.machine.anomaly_detector.models_loaded
                    ? detail.machine.anomaly_detector.is_anomaly
                      ? "Anomaly Flagged"
                      : "Normal Baseline"
                    : "N/A"}
                </span>
              </div>
              <div className="mt-3 font-mono text-3xl font-bold text-slate-100">
                {detail.machine.anomaly_detector.anomaly_score ?? "N/A"}
              </div>
              <p className="mt-2 text-xs text-slate-400">
                {detail.machine.anomaly_detector.interpretation}
              </p>
            </div>

            {/* Latest Sensor Snapshot */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Current Sensor Readings
              </h2>
              <div className="mt-3 grid grid-cols-2 gap-2.5 text-xs">
                <SensorStat
                  label="Air Temp"
                  value={`${detail.machine.latest_readings.air_temperature_k} K`}
                />
                <SensorStat
                  label="Process Temp"
                  value={`${detail.machine.latest_readings.process_temperature_k} K`}
                />
                <SensorStat
                  label="Rotational Speed"
                  value={`${detail.machine.latest_readings.rotational_speed_rpm} rpm`}
                />
                <SensorStat
                  label="Torque"
                  value={`${detail.machine.latest_readings.torque_nm} Nm`}
                />
                <SensorStat
                  label="Tool Wear"
                  value={`${detail.machine.latest_readings.tool_wear_min} min`}
                />
                <SensorStat
                  label="Vibration"
                  value={`${detail.machine.synthetic_vibration_mm_s} mm/s`}
                />
              </div>
            </div>
          </div>

          {/* Time-Series Charts (Chart.js canvas for smooth live curve updates) */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <h3 className="mb-3 text-sm font-semibold text-slate-200">
                Temperature & Tool Wear Trend
              </h3>
              <div className="h-64 w-full">
                <Line data={tempWearChartData} options={baseChartOptions} />
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <h3 className="mb-3 text-sm font-semibold text-slate-200">
                Speed, Torque & Failure-Risk (%) Trend
              </h3>
              <div className="h-64 w-full">
                <Line data={speedTorqueChartData} options={dualAxisOptions} />
              </div>
            </div>
          </div>

          {/* Manual Prediction Sandbox */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
            <div className="flex items-center gap-2">
              <Sliders className="h-4 w-4 text-teal-400" />
              <h3 className="text-sm font-semibold text-slate-100">
                What-If Prediction Sandbox (Live POST /api/predict)
              </h3>
            </div>
            <form
              onSubmit={handleSandboxPredict}
              className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-7"
            >
              <label className="text-xs text-slate-400">
                Type
                <select
                  value={sandboxInput.product_type}
                  onChange={(e) =>
                    setSandboxInput({
                      ...sandboxInput,
                      product_type: e.target.value as "" | "L" | "M" | "H",
                    })
                  }
                  className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-100"
                >
                  <option value="">Select...</option>
                  <option value="L">L</option>
                  <option value="M">M</option>
                  <option value="H">H</option>
                </select>
              </label>
              <NumberInput
                label="Air Temp [K]"
                value={sandboxInput.air_temperature_k}
                step="0.1"
                onChange={(v) => setSandboxInput({ ...sandboxInput, air_temperature_k: v })}
              />
              <NumberInput
                label="Proc Temp [K]"
                value={sandboxInput.process_temperature_k}
                step="0.1"
                onChange={(v) =>
                  setSandboxInput({ ...sandboxInput, process_temperature_k: v })
                }
              />
              <NumberInput
                label="Speed [rpm]"
                value={sandboxInput.rotational_speed_rpm}
                step="1"
                onChange={(v) =>
                  setSandboxInput({ ...sandboxInput, rotational_speed_rpm: v })
                }
              />
              <NumberInput
                label="Torque [Nm]"
                value={sandboxInput.torque_nm}
                step="0.5"
                onChange={(v) => setSandboxInput({ ...sandboxInput, torque_nm: v })}
              />
              <NumberInput
                label="Tool Wear [min]"
                value={sandboxInput.tool_wear_min}
                step="1"
                onChange={(v) => setSandboxInput({ ...sandboxInput, tool_wear_min: v })}
              />
              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={sandboxLoading}
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  {sandboxLoading ? "Running..." : "Predict"}
                </button>
              </div>
            </form>

            {sandboxError && (
              <p className="mt-2 text-xs text-rose-300">{sandboxError}</p>
            )}
            {sandboxResult && (
              <div className="mt-3 flex flex-wrap items-center gap-4 rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <div>
                  <span className="text-slate-400">RF Risk Score: </span>
                  <strong className="font-mono text-slate-100">
                    {sandboxResult.failure_classifier.failure_risk_score !== null
                      ? `${(sandboxResult.failure_classifier.failure_risk_score * 100).toFixed(1)}%`
                      : "N/A"}
                  </strong>
                </div>
                <RiskBandBadge band={sandboxResult.failure_classifier.risk_band} />
                <div>
                  <span className="text-slate-400">Isolation Forest: </span>
                  <strong
                    className={
                      sandboxResult.anomaly_detector.is_anomaly
                        ? "text-rose-300"
                        : "text-emerald-300"
                    }
                  >
                    {sandboxResult.anomaly_detector.is_anomaly ? "Anomaly" : "Normal"} (
                    {sandboxResult.anomaly_detector.anomaly_score})
                  </strong>
                </div>
              </div>
            )}
          </div>

          {/* Recent Machine Alerts */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
            <h3 className="mb-3 text-sm font-semibold text-slate-100">
              Recent Alert History ({detail.machine.machine_id})
            </h3>
            {detail.recent_alerts.length === 0 ? (
              <p className="text-xs text-slate-400">
                No alerts recorded for this machine yet.
              </p>
            ) : (
              <div className="space-y-2">
                {detail.recent_alerts.map((a) => (
                  <div
                    key={a.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <AlertSeverityBadge severity={a.severity} />
                        <AlertStatusBadge status={a.status} />
                        <span className="font-medium text-slate-200">{a.title}</span>
                      </div>
                      <p className="text-slate-400">{a.message}</p>
                    </div>
                    <span className="font-mono text-[11px] text-slate-500">
                      {new Date(a.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function SensorStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2">
      <div className="text-[10px] text-slate-400">{label}</div>
      <div className="font-mono text-xs font-semibold text-slate-100">{value}</div>
    </div>
  );
}

function NumberInput({
  label,
  value,
  step,
  onChange,
}: {
  label: string;
  value: string;
  step: string;
  onChange: (val: string) => void;
}) {
  return (
    <label className="text-xs text-slate-400">
      {label}
      <input
        type="number"
        step={step}
        value={value}
        placeholder="—"
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono text-xs text-slate-100"
      />
    </label>
  );
}
