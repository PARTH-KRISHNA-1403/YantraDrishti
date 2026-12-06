import type { AlertSeverity, AlertStatus, OperatingState, RiskBand } from "../types/api";

export function OperatingStateBadge({ state }: { state: OperatingState }) {
  const styles: Record<OperatingState, string> = {
    normal: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    warning: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    critical: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${styles[state]}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          state === "normal"
            ? "bg-emerald-400"
            : state === "warning"
              ? "bg-amber-400"
              : "bg-rose-400"
        }`}
      />
      {state}
    </span>
  );
}

export function RiskBandBadge({ band }: { band: RiskBand | null }) {
  if (!band) {
    return (
      <span className="inline-flex rounded border border-slate-700 bg-slate-800 px-2 py-0.5 text-xs text-slate-400">
        N/A
      </span>
    );
  }
  const styles: Record<RiskBand, string> = {
    low: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    medium: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    high: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  };
  return (
    <span
      className={`inline-flex rounded border px-2 py-0.5 text-xs font-semibold uppercase ${styles[band]}`}
    >
      {band} risk
    </span>
  );
}

export function AlertSeverityBadge({ severity }: { severity: AlertSeverity }) {
  const styles: Record<AlertSeverity, string> = {
    warning: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    critical: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  };
  return (
    <span
      className={`inline-flex rounded border px-2 py-0.5 text-xs font-semibold uppercase ${styles[severity]}`}
    >
      {severity}
    </span>
  );
}

export function AlertStatusBadge({ status }: { status: AlertStatus }) {
  const styles: Record<AlertStatus, string> = {
    active: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    reviewed: "bg-sky-500/15 text-sky-300 border-sky-500/30",
    resolved: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  };
  return (
    <span
      className={`inline-flex rounded border px-2 py-0.5 text-xs font-medium uppercase ${styles[status]}`}
    >
      {status}
    </span>
  );
}
