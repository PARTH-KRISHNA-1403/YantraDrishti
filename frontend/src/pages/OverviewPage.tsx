import { Activity, AlertOctagon, ArrowRight, CheckCircle2, Cpu, RefreshCw } from "lucide-react";
import type { MachineListResponse } from "../types/api";
import { OperatingStateBadge, RiskBandBadge } from "../components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/StateFeedback";

interface OverviewPageProps {
  fleet: MachineListResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
  onSelectMachine: (machineId: string) => void;
}

export function OverviewPage({
  fleet,
  loading,
  error,
  onRefresh,
  onSelectMachine,
}: OverviewPageProps) {
  if (loading && !fleet) {
    return <LoadingState label="Loading factory overview..." />;
  }
  if (error && !fleet) {
    return <ErrorState message={error} onRetry={onRefresh} />;
  }
  if (!fleet || fleet.machines.length === 0) {
    return (
      <EmptyState
        title="No machines configured"
        description="The backend returned an empty machine fleet."
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">
            Factory Overview Dashboard
          </h1>
          <p className="text-xs text-slate-400">
            Last updated:{" "}
            <span className="font-mono text-slate-300">
              {new Date(fleet.last_updated).toLocaleTimeString()}
            </span>
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {/* Model readiness warning if not trained */}
      {!fleet.models_loaded && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200">
          <strong>Model Status:</strong> {fleet.models_status_message}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <KpiCard
          label="Total Machines"
          value={fleet.total_machines}
          icon={<Cpu className="h-4 w-4 text-sky-400" />}
          accent="border-slate-800"
        />
        <KpiCard
          label="Normal"
          value={fleet.normal_count}
          icon={<CheckCircle2 className="h-4 w-4 text-emerald-400" />}
          accent="border-emerald-500/20"
        />
        <KpiCard
          label="Warning"
          value={fleet.warning_count}
          icon={<Activity className="h-4 w-4 text-amber-400" />}
          accent="border-amber-500/25"
        />
        <KpiCard
          label="Critical"
          value={fleet.critical_count}
          icon={<AlertOctagon className="h-4 w-4 text-rose-400" />}
          accent="border-rose-500/30"
        />
        <KpiCard
          label="Active Alerts"
          value={fleet.active_alerts_count}
          icon={<AlertOctagon className="h-4 w-4 text-rose-400" />}
          accent="border-rose-500/20"
        />
      </div>

      {/* Machine Cards Grid */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {fleet.machines.map((m) => {
          const rf = m.failure_classifier;
          const ad = m.anomaly_detector;
          return (
            <div
              key={m.machine_id}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/75 p-4 transition hover:border-sky-500/40"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm font-bold text-teal-300">
                        {m.machine_id}
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                        Type {m.product_type}
                      </span>
                    </div>
                    <h2 className="mt-0.5 text-sm font-semibold text-slate-100">
                      {m.name}
                    </h2>
                    <p className="text-[11px] text-slate-400">
                      {m.machine_type}
                    </p>
                  </div>
                  <OperatingStateBadge state={m.operating_state} />
                </div>

                {/* Sensor Readings */}
                <div className="mt-4 grid grid-cols-3 gap-2 rounded-lg border border-slate-800/80 bg-slate-950/60 p-2.5 text-xs">
                  <MetricMini
                    label="Air Temp"
                    value={`${m.latest_readings.air_temperature_k} K`}
                  />
                  <MetricMini
                    label="Proc Temp"
                    value={`${m.latest_readings.process_temperature_k} K`}
                  />
                  <MetricMini
                    label="Speed"
                    value={`${m.latest_readings.rotational_speed_rpm} rpm`}
                  />
                  <MetricMini
                    label="Torque"
                    value={`${m.latest_readings.torque_nm} Nm`}
                  />
                  <MetricMini
                    label="Tool Wear"
                    value={`${m.latest_readings.tool_wear_min} min`}
                  />
                  <MetricMini
                    label="Vibration"
                    value={`${m.synthetic_vibration_mm_s} mm/s`}
                  />
                </div>

                {/* Model Outputs */}
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2">
                    <span className="text-slate-400">RF Risk:</span>
                    <span className="font-mono font-semibold text-slate-100">
                      {rf.models_loaded && rf.failure_risk_score !== null
                        ? `${(rf.failure_risk_score * 100).toFixed(1)}%`
                        : "Model not trained"}
                    </span>
                    <RiskBandBadge band={rf.risk_band} />
                  </div>
                  <div className="text-xs">
                    <span className="text-slate-400">Anomaly: </span>
                    <span
                      className={`font-semibold ${
                        ad.is_anomaly ? "text-rose-300" : "text-emerald-300"
                      }`}
                    >
                      {ad.models_loaded
                        ? ad.is_anomaly
                          ? `Yes (${ad.anomaly_score})`
                          : `No (${ad.anomaly_score})`
                        : "N/A"}
                    </span>
                  </div>
                </div>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3">
                <span className="text-[11px] text-slate-400">
                  Active alerts:{" "}
                  <strong className="text-slate-200">{m.active_alert_count}</strong>
                </span>
                <button
                  onClick={() => onSelectMachine(m.machine_id)}
                  className="inline-flex items-center gap-1 text-xs font-medium text-sky-400 hover:text-sky-300"
                >
                  Inspect Machine
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function KpiCard({
  label,
  value,
  icon,
  accent,
}: {
  label: string;
  value: number;
  icon: React.ReactNode;
  accent: string;
}) {
  return (
    <div className={`rounded-xl border ${accent} bg-slate-900/75 p-4`}>
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-400">{label}</span>
        {icon}
      </div>
      <div className="mt-2 font-mono text-2xl font-bold text-slate-100">{value}</div>
    </div>
  );
}

function MetricMini({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[10px] text-slate-400">{label}</div>
      <div className="font-mono text-xs font-medium text-slate-200">{value}</div>
    </div>
  );
}
