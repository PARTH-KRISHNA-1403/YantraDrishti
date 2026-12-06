import type {
  AlertOut,
  AlertStatus,
  CopilotExplainRequest,
  CopilotExplainResponse,
  HealthResponse,
  MachineDetailResponse,
  MachineListResponse,
  MaintenanceNoteCreate,
  MaintenanceNoteOut,
  ModelInfoResponse,
  PredictionResponse,
  ScenarioName,
  SensorReadingsInput,
  ShiftSummaryResponse,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body?.detail)) {
        detail = body.detail
          .map((d: { loc?: unknown[]; msg?: string }) =>
            `${Array.isArray(d.loc) ? d.loc.join(".") : "field"}: ${d.msg ?? "invalid"}`
          )
          .join("; ");
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }

  return response.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<HealthResponse>("/api/health"),
  getMachines: () => request<MachineListResponse>("/api/machines"),
  tickSimulation: () =>
    request<{ status: string; last_updated: string }>("/api/machines/tick", {
      method: "POST",
    }),
  getMachineDetail: (machineId: string) =>
    request<MachineDetailResponse>(`/api/machines/${encodeURIComponent(machineId)}`),
  triggerScenario: (machineId: string, scenario: ScenarioName) =>
    request<MachineDetailResponse>(
      `/api/machines/${encodeURIComponent(machineId)}/scenario`,
      {
        method: "POST",
        body: JSON.stringify({ scenario }),
      }
    ),
  predict: (readings: SensorReadingsInput) =>
    request<PredictionResponse>("/api/predict", {
      method: "POST",
      body: JSON.stringify(readings),
    }),
  getAlerts: (params?: { status?: AlertStatus; machine_id?: string }) => {
    const search = new URLSearchParams();
    if (params?.status) search.set("status", params.status);
    if (params?.machine_id) search.set("machine_id", params.machine_id);
    const qs = search.toString();
    return request<AlertOut[]>(`/api/alerts${qs ? `?${qs}` : ""}`);
  },
  updateAlert: (
    alertId: number,
    payload: { status: AlertStatus; resolution_note?: string }
  ) =>
    request<AlertOut>(`/api/alerts/${alertId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  getMaintenanceNotes: (machineId?: string) => {
    const qs = machineId ? `?machine_id=${encodeURIComponent(machineId)}` : "";
    return request<MaintenanceNoteOut[]>(`/api/maintenance-notes${qs}`);
  },
  createMaintenanceNote: (payload: MaintenanceNoteCreate) =>
    request<MaintenanceNoteOut>("/api/maintenance-notes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getShiftSummary: (machineIds?: string[]) => {
    const search = new URLSearchParams();
    if (machineIds && machineIds.length > 0) {
      for (const id of machineIds) search.append("machine_ids", id);
    }
    const qs = search.toString();
    return request<ShiftSummaryResponse>(`/api/reports/shift-summary${qs ? `?${qs}` : ""}`);
  },
  getModelsInfo: () => request<ModelInfoResponse>("/api/models/info"),
  explainCopilot: (payload: CopilotExplainRequest) =>
    request<CopilotExplainResponse>("/api/copilot/explain", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
