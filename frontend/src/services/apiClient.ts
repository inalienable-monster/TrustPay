import type {
  AuditLogItem,
  AuthUser,
  DashboardAnalytics,
  FraudAlertItem,
  HealthResponse,
  InspectionHistoryResponse,
  LoginResponse,
  ModelAnalyticsResponse,
  PredictResponse,
  QrInspectionResponse,
  ServerInspectionResponse,
  SystemStatusResponse,
  TransactionDetail,
  TransactionRecord,
} from "../types/api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TOKEN_STORAGE_KEY = "trustpay_access_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  details?: string[];

  constructor(status: number, message: string, details?: string[]) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    let msg = `API error ${response.status}: ${response.statusText}`;
    let details: string[] | undefined;
    try {
      const body = (await response.json()) as {
        message?: string;
        details?: string[];
      };
      if (body.message) msg = body.message;
      if (Array.isArray(body.details)) details = body.details;
    } catch {
      // Ignore JSON parse failure
    }
    throw new ApiError(response.status, msg, details);
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>("/health"),
  getStatus: () => request<SystemStatusResponse>("/status"),

  login: (username: string, password: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  logout: () => request<{ status: string }>("/auth/logout", { method: "POST" }),
  me: () => request<AuthUser>("/auth/me"),

  predictTransaction: (payload: Record<string, unknown>) =>
    request<PredictResponse>("/transactions/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getTransactions: (params?: {
    risk_level?: string;
    search?: string;
    start_date?: string;
    end_date?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.risk_level) qs.set("risk_level", params.risk_level);
    if (params?.search) qs.set("search", params.search);
    if (params?.start_date) qs.set("start_date", params.start_date);
    if (params?.end_date) qs.set("end_date", params.end_date);
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    if (params?.offset !== undefined) qs.set("offset", String(params.offset));
    const query = qs.toString();
    return request<{
      items: TransactionRecord[];
      total: number;
      limit: number;
      offset: number;
    }>(`/transactions${query ? `?${query}` : ""}`);
  },

  getTransactionDetail: (id: number) =>
    request<TransactionDetail>(`/transactions/${id}`),

  getDashboard: (params?: { start_date?: string; end_date?: string }) => {
    const qs = new URLSearchParams();
    if (params?.start_date) qs.set("start_date", params.start_date);
    if (params?.end_date) qs.set("end_date", params.end_date);
    const query = qs.toString();
    return request<DashboardAnalytics>(
      `/analytics/dashboard${query ? `?${query}` : ""}`
    );
  },

  getModelAnalytics: () => request<ModelAnalyticsResponse>("/analytics/models"),

  getAuditLogs: (limit = 12) =>
    request<{ items: AuditLogItem[]; total: number }>(`/audit-logs?limit=${limit}`),

  getAlerts: (params?: { status?: string; risk_level?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.risk_level) qs.set("risk_level", params.risk_level);
    const query = qs.toString();
    return request<{ items: FraudAlertItem[]; total: number }>(
      `/alerts${query ? `?${query}` : ""}`
    );
  },

  reviewAlert: (
    alertId: number,
    payload: { status: string; review_notes: string }
  ) =>
    request<FraudAlertItem>(`/alerts/${alertId}/review`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  inspectQr: (payload: {
    qr_payload: string;
    expected_merchant?: string;
    expected_amount?: number;
    expected_currency?: string;
  }) =>
    request<QrInspectionResponse>("/inspector/qr", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  inspectServer: (payload: {
    server_url: string;
    tls_version?: string;
    latency_ms?: number;
    error_rate_percent?: number;
    pci_dss_compliant?: boolean;
    security_headers_present?: boolean;
    live_probe?: boolean;
  }) =>
    request<ServerInspectionResponse>("/inspector/server", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getInspectionHistory: (params?: { type?: "QR" | "SERVER"; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.type) qs.set("type", params.type);
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    const query = qs.toString();
    return request<InspectionHistoryResponse>(
      `/inspector/history${query ? `?${query}` : ""}`
    );
  },

  downloadCsvReport: async () => {
    const token = getStoredToken();
    const response = await fetch(`${API_BASE_URL}/reports/export?format=csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      throw new ApiError(response.status, "Failed to export CSV report.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "trustpay_risk_report.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
