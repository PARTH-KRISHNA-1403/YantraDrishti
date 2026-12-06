import { useEffect, useState } from "react";
import { Check, ClipboardList, MessageSquarePlus, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import type { AlertOut, AlertStatus, MachineSummary, MaintenanceNoteOut } from "../types/api";
import { AlertSeverityBadge, AlertStatusBadge } from "../components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/StateFeedback";

interface AlertsPageProps {
  machines: MachineSummary[];
  onAlertsChanged: () => void;
}

export function AlertsPage({ machines, onAlertsChanged }: AlertsPageProps) {
  const [alerts, setAlerts] = useState<AlertOut[]>([]);
  const [notes, setNotes] = useState<MaintenanceNoteOut[]>([]);
  const [statusFilter, setStatusFilter] = useState<"" | AlertStatus>("active");
  const [machineFilter, setMachineFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [resolutionDrafts, setResolutionDrafts] = useState<Record<number, string>>({});

  const [noteMachine, setNoteMachine] = useState(machines[0]?.machine_id ?? "M-101");
  const [noteAuthor, setNoteAuthor] = useState("Operator");
  const [noteText, setNoteText] = useState("");
  const [savingNote, setSavingNote] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [alertList, noteList] = await Promise.all([
        api.getAlerts({
          status: statusFilter || undefined,
          machine_id: machineFilter || undefined,
        }),
        api.getMaintenanceNotes(machineFilter || undefined),
      ]);
      setAlerts(alertList);
      setNotes(noteList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load alerts");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter, machineFilter]);

  const handleUpdateAlert = async (alertId: number, status: AlertStatus) => {
    try {
      await api.updateAlert(alertId, {
        status,
        resolution_note: resolutionDrafts[alertId] || undefined,
      });
      await loadData();
      onAlertsChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update alert");
    }
  };

  const handleCreateNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setSavingNote(true);
    try {
      await api.createMaintenanceNote({
        machine_id: noteMachine,
        author: noteAuthor.trim() || "Operator",
        note: noteText.trim(),
      });
      setNoteText("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save maintenance note");
    } finally {
      setSavingNote(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">
            Alerts & Maintenance Log
          </h1>
          <p className="text-xs text-slate-400">
            Persisted in local SQLite. Review/resolve alerts and log operator maintenance notes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as "" | AlertStatus)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="reviewed">Reviewed</option>
            <option value="resolved">Resolved</option>
          </select>

          <select
            value={machineFilter}
            onChange={(e) => setMachineFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100"
          >
            <option value="">All Machines</option>
            {machines.map((m) => (
              <option key={m.machine_id} value={m.machine_id}>
                {m.machine_id} ({m.name})
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && <ErrorState message={error} onRetry={loadData} />}
      {loading && <LoadingState label="Loading alerts and maintenance notes..." />}

      {!loading && !error && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3 lg:col-span-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              Alerts ({alerts.length})
            </div>

            {alerts.length === 0 ? (
              <EmptyState
                title="No matching alerts"
                description="No alerts match the current filter criteria."
              />
            ) : (
              alerts.map((a) => (
                <div
                  key={a.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 text-xs"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono font-bold text-teal-300">
                        {a.machine_id}
                      </span>
                      <AlertSeverityBadge severity={a.severity} />
                      <AlertStatusBadge status={a.status} />
                      <span className="font-semibold text-slate-100">{a.title}</span>
                    </div>
                    <span className="font-mono text-[11px] text-slate-400">
                      {new Date(a.created_at).toLocaleString()}
                    </span>
                  </div>

                  <p className="mt-2 text-slate-300">{a.message}</p>

                  <div className="mt-2 flex flex-wrap gap-3 font-mono text-[11px] text-slate-400">
                    <span>
                      RF Risk:{" "}
                      <strong className="text-slate-200">
                        {a.failure_risk_score !== null
                          ? `${(a.failure_risk_score * 100).toFixed(1)}% (${a.risk_band})`
                          : "N/A"}
                      </strong>
                    </span>
                    <span>
                      IF Anomaly:{" "}
                      <strong className="text-slate-200">
                        {a.is_anomaly ? `Yes (${a.anomaly_score})` : `No (${a.anomaly_score})`}
                      </strong>
                    </span>
                  </div>

                  {a.resolution_note && (
                    <div className="mt-2 rounded border border-emerald-500/20 bg-emerald-950/20 p-2 text-emerald-200">
                      <strong>Resolution note:</strong> {a.resolution_note}
                    </div>
                  )}

                  {a.status !== "resolved" && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-800 pt-3">
                      <input
                        type="text"
                        placeholder="Optional review/resolution note..."
                        value={resolutionDrafts[a.id] ?? ""}
                        onChange={(e) =>
                          setResolutionDrafts({
                            ...resolutionDrafts,
                            [a.id]: e.target.value,
                          })
                        }
                        className="min-w-[200px] flex-1 rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-100"
                      />
                      {a.status === "active" && (
                        <button
                          onClick={() => handleUpdateAlert(a.id, "reviewed")}
                          className="rounded border border-sky-500/30 bg-sky-500/15 px-2.5 py-1 font-medium text-sky-200 hover:bg-sky-500/25"
                        >
                          Mark Reviewed
                        </button>
                      )}
                      <button
                        onClick={() => handleUpdateAlert(a.id, "resolved")}
                        className="inline-flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-1 font-medium text-emerald-200 hover:bg-emerald-500/25"
                      >
                        <Check className="h-3.5 w-3.5" />
                        Resolve
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="space-y-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
                <MessageSquarePlus className="h-4 w-4 text-teal-400" />
                Add Maintenance Note
              </div>
              <form onSubmit={handleCreateNote} className="mt-3 space-y-2.5 text-xs">
                <label className="block text-slate-400">
                  Machine
                  <select
                    value={noteMachine}
                    onChange={(e) => setNoteMachine(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                  >
                    {machines.map((m) => (
                      <option key={m.machine_id} value={m.machine_id}>
                        {m.machine_id} — {m.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-slate-400">
                  Author
                  <input
                    type="text"
                    value={noteAuthor}
                    onChange={(e) => setNoteAuthor(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                  />
                </label>
                <label className="block text-slate-400">
                  Note
                  <textarea
                    rows={3}
                    required
                    placeholder="Record inspection findings or maintenance action..."
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                  />
                </label>
                <button
                  type="submit"
                  disabled={savingNote}
                  className="w-full rounded-lg bg-teal-600 px-3 py-1.5 font-semibold text-white hover:bg-teal-500 disabled:opacity-50"
                >
                  {savingNote ? "Saving..." : "Save Maintenance Note"}
                </button>
              </form>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
              <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-100">
                <ClipboardList className="h-4 w-4 text-sky-400" />
                Maintenance History ({notes.length})
              </div>
              {notes.length === 0 ? (
                <p className="text-xs text-slate-400">No maintenance notes recorded yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {notes.map((n) => (
                    <div
                      key={n.id}
                      className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-semibold text-teal-300">
                          {n.machine_id}
                        </span>
                        <span className="text-[11px] text-slate-400">{n.author}</span>
                      </div>
                      <p className="mt-1 text-slate-200">{n.note}</p>
                      <div className="mt-1 font-mono text-[10px] text-slate-500">
                        {new Date(n.created_at).toLocaleString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
