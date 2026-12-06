export type ProductType = "L" | "M" | "H";
export type OperatingState = "normal" | "warning" | "critical";
export type RiskBand = "low" | "medium" | "high";
export type ScenarioName =
  | "normal"
  | "temp_rise"
  | "torque_rpm"
  | "tool_wear"
  | "combined_abnormal";
export type AlertSeverity = "warning" | "critical";
export type AlertStatus = "active" | "reviewed" | "resolved";

export interface SensorReadingsInput {
  product_type: ProductType;
  air_temperature_k: number;
  process_temperature_k: number;
  rotational_speed_rpm: number;
  torque_nm: number;
  tool_wear_min: number;
}

export interface FailureRiskOutput {
  models_loaded: boolean;
  status_message: string;
  predicted_class: number | null;
  failure_risk_score: number | null;
  risk_band: RiskBand | null;
  model_name: string | null;
  model_version: string | null;
  estimate_label: string;
}

export interface AnomalyOutput {
  models_loaded: boolean;
  status_message: string;
  is_anomaly: boolean | null;
  anomaly_score: number | null;
  score_threshold: number | null;
  model_name: string | null;
  model_version: string | null;
  interpretation: string;
}

export interface PredictionResponse {
  readings: SensorReadingsInput;
  failure_classifier: FailureRiskOutput;
  anomaly_detector: AnomalyOutput;
}

export interface TelemetryPoint {
  timestamp: string;
  readings: SensorReadingsInput;
  synthetic_vibration_mm_s: number;
  operating_state: OperatingState;
  failure_risk_score: number | null;
  risk_band: RiskBand | null;
  is_anomaly: boolean | null;
  anomaly_score: number | null;
}

export interface MachineSummary {
  machine_id: string;
  name: string;
  machine_type: string;
  product_type: ProductType;
  scenario: ScenarioName;
  operating_state: OperatingState;
  last_updated: string;
  latest_readings: SensorReadingsInput;
  synthetic_vibration_mm_s: number;
  failure_classifier: FailureRiskOutput;
  anomaly_detector: AnomalyOutput;
  active_alert_count: number;
}

export interface MachineListResponse {
  is_simulated: boolean;
  disclaimer: string;
  last_updated: string;
  total_machines: number;
  normal_count: number;
  warning_count: number;
  critical_count: number;
  active_alerts_count: number;
  models_loaded: boolean;
  models_status_message: string;
  machines: MachineSummary[];
}

export interface AlertOut {
  id: number;
  machine_id: string;
  created_at: string;
  severity: AlertSeverity;
  title: string;
  message: string;
  status: AlertStatus;
  triggering_readings: Record<string, unknown>;
  failure_risk_score: number | null;
  risk_band: string | null;
  is_anomaly: boolean;
  anomaly_score: number | null;
  reviewed_at: string | null;
  resolution_note: string | null;
}

export interface MachineDetailResponse {
  is_simulated: boolean;
  disclaimer: string;
  machine: MachineSummary;
  recent_history: TelemetryPoint[];
  recent_alerts: AlertOut[];
}

export interface MaintenanceNoteOut {
  id: number;
  machine_id: string;
  alert_id: number | null;
  author: string;
  note: string;
  created_at: string;
}

export interface MaintenanceNoteCreate {
  machine_id: string;
  alert_id?: number | null;
  author: string;
  note: string;
}

export interface ShiftSummaryResponse {
  generated_at: string;
  is_simulated: boolean;
  disclaimer: string;
  selected_machine_ids: string[];
  machines: MachineSummary[];
  active_alerts: AlertOut[];
  ai_summary_available: boolean;
  ai_summary: string | null;
  ai_status_message: string;
}

export interface ModelInfoResponse {
  models_loaded: boolean;
  status_message: string;
  dataset_info: {
    name: string;
    source: string;
    doi: string;
    synthetic_disclosure: string;
  };
  failure_model_meta: Record<string, unknown> | null;
  anomaly_model_meta: Record<string, unknown> | null;
  evaluation_metrics: {
    generated_at_utc?: string;
    dataset?: string;
    random_forest_classifier?: {
      test_rows: number;
      test_positive_count: number;
      accuracy: number;
      precision: number;
      recall: number;
      f1_score: number;
      pr_auc: number;
      roc_auc: number;
      confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
    };
    isolation_forest_anomaly_detector?: {
      test_rows: number;
      overall_anomaly_rate_pct: number;
      anomaly_rate_on_non_failure_pct: number;
      anomaly_rate_on_failure_pct: number;
      score_quantiles: Record<string, number>;
    };
  } | null;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  models_loaded: boolean;
  models_status: string;
  telemetry_simulated: boolean;
}

export interface CopilotExplainRequest {
  question: string;
  machine_id?: string | null;
}

export interface CopilotExplainResponse {
  question: string;
  machine_id: string | null;
  answer: string;
  used_llm: boolean;
  fallback_mode: boolean;
  provider: string;
  status_message: string;
  grounded_machine_ids: string[];
  disclaimer: string;
}
