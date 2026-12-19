export interface HealthResponse {
  status: string;
  service: string;
  timestamp: string;
}

export interface SystemStatusResponse {
  phase: string;
  api_version: string;
  database_dialect: string;
  modules: {
    backend: string;
    database: string;
    ml_engine: string;
    risk_scoring: string;
  };
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  role: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";
export type AlertStatus = "OPEN" | "IN_REVIEW" | "APPROVED" | "ESCALATED" | "DISMISSED";

export interface TransactionRecord {
  transaction_id: number;
  transaction_ref: string;
  time_seconds: number;
  amount: number;
  currency: string;
  channel: string;
  merchant_name: string;
  created_at: string;
  prediction_id: number;
  model_name: string;
  fraud_probability: number;
  fraud_probability_percent: number;
  safe_payment_score?: number;
  safety_verdict?: "SAFE" | "CAUTION" | "UNSAFE";
  predicted_class: number;
  predicted_label: string;
  risk_level: RiskLevel;
  suggested_action: string;
  auto_decline_enabled: number | boolean;
}

export interface TransactionDetail extends TransactionRecord {
  decision_threshold: number;
  features: Record<string, number>;
  limitations: string[];
}

export interface PredictResponse {
  transaction_id: number;
  transaction_ref: string;
  prediction_id: number;
  alert_id: number | null;
  amount: number;
  currency: string;
  channel: string;
  merchant_name: string;
  fraud_probability: number;
  fraud_probability_percent: number;
  safe_payment_score?: number;
  safety_verdict?: "SAFE" | "CAUTION" | "UNSAFE";
  predicted_class: number;
  predicted_label: string;
  model_decision_threshold: number;
  risk_level: RiskLevel;
  suggested_action: string;
  auto_decline_enabled: boolean;
  thresholds_used: {
    low_max: number;
    medium_max: number;
  };
  model_info: {
    selected_model: string;
    pr_auc?: number;
    roc_auc?: number;
  };
  limitations: string[];
}

export interface DashboardAnalytics {
  total_transactions: number;
  genuine_count: number;
  fraud_count: number;
  total_volume_amount: number;
  average_fraud_probability_percent: number;
  average_safe_payment_score?: number;
  risk_distribution: {
    LOW: number;
    MEDIUM: number;
    HIGH: number;
  };
  daily_series: Array<{
    date: string;
    total: number;
    fraud: number;
    high_risk: number;
  }>;
  alerts: {
    total_alerts: number;
    open_alerts_count: number;
  };
  model_info: {
    selected_model: string;
    tuned_threshold: number;
    test_metrics: {
      precision?: number;
      recall?: number;
      f1?: number;
      roc_auc?: number;
      pr_auc?: number;
    };
  };
}

export interface FraudAlertItem {
  alert_id: number;
  transaction_id: number;
  transaction_ref: string;
  amount: number;
  currency: string;
  channel: string;
  merchant_name: string;
  prediction_id: number;
  fraud_probability_percent: number;
  risk_level: "MEDIUM" | "HIGH";
  status: AlertStatus;
  review_notes: string | null;
  reviewed_by_user_id: number | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface ModelComparisonEntry {
  name: string;
  best_params: Record<string, unknown>;
  cv_pr_auc: number;
  cv_f1_at_tuned_threshold: number;
  tuned_threshold: number;
  test_metrics: {
    threshold: number;
    precision: number;
    recall: number;
    f1: number;
    roc_auc: number;
    pr_auc: number;
    confusion_matrix: {
      tn: number;
      fp: number;
      fn: number;
      tp: number;
    };
  };
}

export interface ModelAnalyticsResponse {
  model_metadata: {
    selected_model: string;
    selection_criterion: string;
    tuned_threshold: number;
    cv_strategy: string;
    test_set_rows: number;
    test_set_fraud_count: number;
    trained_at_utc: string;
    selected_model_test_metrics: ModelComparisonEntry["test_metrics"];
    all_models_comparison: ModelComparisonEntry[];
  };
  class_distribution: {
    genuine_count: number;
    genuine_percent: number;
    fraud_count: number;
    fraud_percent: number;
  };
  top_correlated_features: Array<{
    feature: string;
    pearson_r_with_class: number;
  }>;
  calibration: {
    brier_score: number;
    expected_calibration_error_ece: number;
    provisional_band_evaluation?: Record<
      string,
      { count: number; fraud_count: number; observed_fraud_rate_percent: number }
    >;
  };
}

export interface AuditLogItem {
  id: number;
  actor_username: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  details_json: string | null;
  ip_address: string | null;
  created_at: string;
}

export type InspectionVerdict = "SAFE" | "CAUTION" | "UNSAFE";

export interface InspectorViolation {
  code: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  title: string;
  description: string;
  remediation: string;
  penalty: number;
}

export interface PredictedIssue {
  issue_code: string;
  title: string;
  likelihood: "HIGH" | "MEDIUM" | "LOW";
  timeframe: string;
  impact: string;
  preventive_action: string;
}

export interface QrInspectionResponse {
  inspection_id: number;
  inspection_type: "QR";
  qr_payload_preview: string;
  safe_score: number;
  verdict: InspectionVerdict;
  violation_count: number;
  violations: InspectorViolation[];
  predicted_issues: PredictedIssue[];
  parsed_fields: Record<string, string | null>;
}

export interface ServerInspectionResponse {
  inspection_id: number;
  inspection_type: "SERVER";
  server_url: string;
  safe_score: number;
  verdict: InspectionVerdict;
  violation_count: number;
  violations: InspectorViolation[];
  predicted_issues: PredictedIssue[];
  telemetry: {
    scheme: string;
    host: string;
    tls_version: string;
    latency_ms: number | null;
    error_rate_percent: number | null;
    pci_dss_compliant: boolean;
    probe: Record<string, unknown>;
  };
}

export interface InspectionHistoryItem {
  inspection_id: number;
  inspection_type: "QR" | "SERVER";
  target_summary: string;
  safe_score: number;
  verdict: InspectionVerdict;
  violation_count: number;
  violations: InspectorViolation[];
  predicted_issues: PredictedIssue[];
  created_at: string;
}

export interface InspectionHistoryResponse {
  items: InspectionHistoryItem[];
  summary: {
    total_inspections: number;
    average_safe_score: number;
    total_violations: number;
    unsafe_count: number;
  };
}
