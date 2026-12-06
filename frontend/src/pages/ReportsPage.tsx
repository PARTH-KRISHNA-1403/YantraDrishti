import { useEffect, useState } from "react";
import { FileText, Printer, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import type { ShiftSummaryResponse } from "../types/api";
import { OperatingStateBadge, RiskBandBadge } from "../components/StatusBadge";
import { ErrorState, LoadingState } from "../components/StateFeedback";

export function ReportsPage() {
  const [report, setReport] = useState<ShiftSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadReport = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getShiftSummary();
      setReport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load shift summary");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReport();
  }, []);

  if (loading && !report) return <LoadingState label="Generating shift summary..." />;
  if (error && !report) return <ErrorState message={error} onRetry={loadReport} />;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-semibold text-slate-100">
            <FileText className="h-5 w-5 text-teal-400" />
            Shift Inspection Summary
          </h1>
          <p className="text-xs text-slate-400">
            Generated at:{" "}
            <span className="font-mono text-slate-300">
              {new Date(report.generated_at).toLocaleString()}
            </span>
          </p>
        </div>
        <div className="no-print flex items-center gap-2">
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <Printer className="h-3.5 w-3.5" />
            Print Report
          </button>
          <button
            onClick={loadReport}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Regenerate Report
          </button>
        </div>
      </div>

      <div className="rounded-lg border border-sky-500/30 bg-sky-950/30 p-3 text-xs text-sky-200">
        <strong>Disclosure:</strong> {report.disclaimer} {report.ai_status_message}
      </div>

      {report.ai_summary_available && report.ai_summary && (
        <div className="rounded-xl border border-teal-500/30 bg-teal-950/20 p-4 text-xs">
          <h2 className="font-semibold text-teal-300">AI-Generated Shift Summary</h2>
          <p className="mt-2 whitespace-pre-line leading-relaxed text-slate-200">
            {report.ai_summary}
          </p>
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/75">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
            <tr>
              <th className="px-4 py-3">Machine</th>
              <th className="px-4 py-3">State</th>
              <th className="px-4 py-3">Air / Proc Temp</th>
              <th className="px-4 py-3">RPM / Torque</th>
              <th className="px-4 py-3">Tool Wear</th>
              <th className="px-4 py-3">RF Risk Estimate</th>
              <th className="px-4 py-3">Anomaly</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {report.machines.map((m) => (
              <tr key={m.machine_id} className="hover:bg-slate-800/30">
                <td className="px-4 py-3">
                  <div className="font-mono font-bold text-teal-300">{m.machine_id}</div>
                  <div className="text-[11px] text-slate-400">{m.name}</div>
                </td>
                <td className="px-4 py-3">
                  <OperatingStateBadge state={m.operating_state} />
                </td>
                <td className="px-4 py-3 font-mono text-slate-200">
                  {m.latest_readings.air_temperature_k} K /{" "}
                  {m.latest_readings.process_temperature_k} K
                </td>
                <td className="px-4 py-3 font-mono text-slate-200">
                  {m.latest_readings.rotational_speed_rpm} rpm /{" "}
                  {m.latest_readings.torque_nm} Nm
                </td>
                <td className="px-4 py-3 font-mono text-slate-200">
                  {m.latest_readings.tool_wear_min} min
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-slate-100">
                      {m.failure_classifier.failure_risk_score !== null
                        ? `${(m.failure_classifier.failure_risk_score * 100).toFixed(1)}%`
                        : "N/A"}
                    </span>
                    <RiskBandBadge band={m.failure_classifier.risk_band} />
                  </div>
                </td>
                <td className="px-4 py-3 font-mono">
                  <span
                    className={
                      m.anomaly_detector.is_anomaly
                        ? "text-rose-300"
                        : "text-emerald-300"
                    }
                  >
                    {m.anomaly_detector.is_anomaly ? "Flagged" : "Normal"} (
                    {m.anomaly_detector.anomaly_score ?? "N/A"})
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
        <h2 className="text-sm font-semibold text-slate-100">
          Active Alerts Included in Shift ({report.active_alerts.length})
        </h2>
        {report.active_alerts.length === 0 ? (
          <p className="mt-2 text-xs text-slate-400">No active alerts at report time.</p>
        ) : (
          <ul className="mt-2 space-y-2 text-xs">
            {report.active_alerts.map((a) => (
              <li
                key={a.id}
                className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-slate-300"
              >
                <strong className="font-mono text-teal-300">{a.machine_id}</strong>:{" "}
                {a.message}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
