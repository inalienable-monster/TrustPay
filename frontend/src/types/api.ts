export interface HealthResponse {
  status: string;
  service: string;
  timestamp: string;
}

export interface SystemStatusResponse {
  phase: string;
  api_version: string;
  modules: {
    backend: string;
    database: string;
    ml_engine: string;
    risk_scoring: string;
  };
}
