import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { Table, type TableColumn } from "../components/ui/Table";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { ApiError, apiClient } from "../services/apiClient";
import type {
  InspectionHistoryItem,
  InspectionHistoryResponse,
  InspectionVerdict,
  InspectorViolation,
  PredictedIssue,
  QrInspectionResponse,
  ServerInspectionResponse,
} from "../types/api";

const verdictTone: Record<InspectionVerdict, BadgeTone> = {
  SAFE: "low",
  CAUTION: "medium",
  UNSAFE: "high",
};

const severityTone: Record<"HIGH" | "MEDIUM" | "LOW", BadgeTone> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
};

const historyColumns: TableColumn<InspectionHistoryItem>[] = [
  {
    key: "type",
    header: "Type",
    render: (row) => (
      <span className="font-mono text-xs font-semibold">{row.inspection_type}</span>
    ),
  },
  {
    key: "target",
    header: "Target",
    render: (row) => (
      <span className="font-mono text-xs break-all line-clamp-1">
        {row.target_summary}
      </span>
    ),
  },
  {
    key: "score",
    header: "Safe Score",
    align: "right",
    render: (row) => (
      <span className="font-mono font-semibold tabular-nums">
        {row.safe_score.toFixed(1)} / 100
      </span>
    ),
  },
  {
    key: "violations",
    header: "Violations",
    align: "right",
    render: (row) => (
      <span className="font-mono tabular-nums">{row.violation_count}</span>
    ),
  },
  {
    key: "verdict",
    header: "Verdict",
    render: (row) => (
      <Badge tone={verdictTone[row.verdict]}>{row.verdict}</Badge>
    ),
  },
];

function InspectionResultPanel({
  title,
  safeScore,
  verdict,
  violations,
  predictedIssues,
}: {
  title: string;
  safeScore: number;
  verdict: InspectionVerdict;
  violations: InspectorViolation[];
  predictedIssues: PredictedIssue[];
}) {
  return (
    <div className="space-y-4">
      <Card title={title}>
        <div className="space-y-3 text-sm">
          <div className="flex items-center justify-between border-b border-borderDefault pb-3">
            <span className="text-textSecondary">Safe Score</span>
            <span className="font-mono text-lg font-bold tabular-nums text-textPrimary">
              {safeScore.toFixed(1)} / 100
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-textSecondary">Safety Verdict</span>
            <Badge tone={verdictTone[verdict]}>{verdict}</Badge>
          </div>
        </div>
      </Card>

      <Card
        title={`Detected Violations (${violations.length})`}
        subtitle="Active policy, integrity, or security violations"
      >
        {violations.length === 0 ? (
          <p className="text-sm text-textSecondary">
            No violations detected. Target meets all checked integrity and security rules.
          </p>
        ) : (
          <div className="space-y-3">
            {violations.map((v, idx) => (
              <div
                key={`${v.code}-${idx}`}
                className="border border-borderDefault rounded-sm p-3 bg-subtle space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-textPrimary">
                    {v.title}
                  </span>
                  <Badge tone={severityTone[v.severity]}>{v.severity}</Badge>
                </div>
                <p className="text-xs font-mono text-textSecondary">{v.code}</p>
                <p className="text-xs text-textSecondary">{v.description}</p>
                <p className="text-xs text-textPrimary">
                  <span className="font-semibold">Remediation:</span> {v.remediation}
                </p>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card
        title={`Predicted Future Issues (${predictedIssues.length})`}
        subtitle="Forward-looking risk forecast based on detected violations"
      >
        <div className="space-y-3">
          {predictedIssues.map((pred) => (
            <div
              key={pred.issue_code}
              className="border border-borderDefault rounded-sm p-3 space-y-1.5"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-textPrimary">
                  {pred.title}
                </span>
                <Badge tone={severityTone[pred.likelihood]}>
                  {pred.likelihood} LIKELIHOOD
                </Badge>
              </div>
              <p className="text-xs text-textSecondary">
                <span className="font-semibold text-textPrimary">Timeframe:</span>{" "}
                {pred.timeframe}
              </p>
              <p className="text-xs text-textSecondary">{pred.impact}</p>
              <p className="text-xs text-textPrimary">
                <span className="font-semibold">Preventive Action:</span>{" "}
                {pred.preventive_action}
              </p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export function SecurityInspectorPage() {
  const [mode, setMode] = useState<"QR" | "SERVER">("QR");

  // QR state
  const [qrPayload, setQrPayload] = useState(
    "upi://pay?pa=northstar@okicici&pn=Northstar%20Cloud&am=149.62&cu=USD&mc=5734&tr=TXN20261219"
  );
  const [expectedMerchant, setExpectedMerchant] = useState("Northstar Cloud");
  const [expectedAmount, setExpectedAmount] = useState("149.62");
  const [expectedCurrency, setExpectedCurrency] = useState("USD");
  const [qrResult, setQrResult] = useState<QrInspectionResponse | null>(null);

  // Server state
  const [serverUrl, setServerUrl] = useState("https://api.trustpay-gateway.example/v1/charge");
  const [tlsVersion, setTlsVersion] = useState("TLSv1.3");
  const [latencyMs, setLatencyMs] = useState("185");
  const [errorRatePercent, setErrorRatePercent] = useState("0.2");
  const [pciCompliant, setPciCompliant] = useState(true);
  const [securityHeaders, setSecurityHeaders] = useState(true);
  const [liveProbe, setLiveProbe] = useState(false);
  const [serverResult, setServerResult] = useState<ServerInspectionResponse | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [history, setHistory] = useState<InspectionHistoryResponse | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const resp = await apiClient.getInspectionHistory({ limit: 15 });
      setHistory(resp);
    } catch {
      // Keep page usable even if history fetch fails transiently
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const handleQrSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiClient.inspectQr({
        qr_payload: qrPayload,
        expected_merchant: expectedMerchant || undefined,
        expected_amount: expectedAmount ? Number(expectedAmount) : undefined,
        expected_currency: expectedCurrency || undefined,
      });
      setQrResult(res);
      void loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to inspect QR payload.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleServerSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiClient.inspectServer({
        server_url: serverUrl,
        tls_version: tlsVersion,
        latency_ms: latencyMs ? Number(latencyMs) : undefined,
        error_rate_percent: errorRatePercent ? Number(errorRatePercent) : undefined,
        pci_dss_compliant: pciCompliant,
        security_headers_present: securityHeaders,
        live_probe: liveProbe,
      });
      setServerResult(res);
      void loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to inspect payment server.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant={mode === "QR" ? "primary" : "secondary"}
          onClick={() => {
            setMode("QR");
            setError(null);
          }}
        >
          QR Payment Inspector
        </Button>
        <Button
          variant={mode === "SERVER" ? "primary" : "secondary"}
          onClick={() => {
            setMode("SERVER");
            setError(null);
          }}
        >
          Payment Server Inspector
        </Button>
      </div>

      {error && <ErrorState message={error} />}

      {mode === "QR" ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <Card
              title="QR Payment Payload Analysis"
              subtitle="Detect UPI/URL tampering, phishing links, and predict downstream settlement risks"
              actions={
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setQrPayload(
                        "upi://pay?pa=northstar@okicici&pn=Northstar%20Cloud&am=149.62&cu=USD&mc=5734&tr=TXN20261219"
                      );
                      setExpectedMerchant("Northstar Cloud");
                      setExpectedAmount("149.62");
                      setExpectedCurrency("USD");
                    }}
                  >
                    Safe UPI Preset
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setQrPayload(
                        "upi://pay?pa=refund-desk@ybl&pn=Urgent%20Refund%20Claim&am=950.00&cu=INR&url=http://bit.ly/claim-refund"
                      );
                      setExpectedMerchant("Northstar Cloud");
                      setExpectedAmount("149.62");
                      setExpectedCurrency("USD");
                    }}
                  >
                    Tampered / Phishing QR
                  </Button>
                </div>
              }
            >
              <form onSubmit={handleQrSubmit} className="space-y-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                    QR Payload (UPI URI or Payment URL)
                  </label>
                  <textarea
                    rows={3}
                    className="tp-input font-mono text-xs"
                    value={qrPayload}
                    onChange={(e) => setQrPayload(e.target.value)}
                    placeholder="upi://pay?pa=... or https://..."
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <Input
                    label="Expected Merchant"
                    value={expectedMerchant}
                    onChange={(e) => setExpectedMerchant(e.target.value)}
                  />
                  <Input
                    label="Expected Amount"
                    type="number"
                    step="any"
                    value={expectedAmount}
                    onChange={(e) => setExpectedAmount(e.target.value)}
                  />
                  <Input
                    label="Expected Currency"
                    value={expectedCurrency}
                    onChange={(e) => setExpectedCurrency(e.target.value)}
                  />
                </div>

                <div className="pt-2 border-t border-borderDefault">
                  <Button type="submit" disabled={submitting}>
                    {submitting ? "Inspecting QR..." : "Inspect QR Payload"}
                  </Button>
                </div>
              </form>
            </Card>
          </div>

          <div>
            {qrResult ? (
              <InspectionResultPanel
                title="QR Inspection Result"
                safeScore={qrResult.safe_score}
                verdict={qrResult.verdict}
                violations={qrResult.violations}
                predictedIssues={qrResult.predicted_issues}
              />
            ) : (
              <Card title="QR Inspection Result">
                <p className="text-sm text-textSecondary">
                  Submit a QR payment URI or URL to compute its Safe Score, inspect violations, and forecast future issues.
                </p>
              </Card>
            )}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <Card
              title="Payment Server & Gateway Inspection"
              subtitle="Audit TLS, latency, error rates, security headers, and PCI-DSS posture"
              actions={
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setServerUrl("https://api.trustpay-gateway.example/v1/charge");
                      setTlsVersion("TLSv1.3");
                      setLatencyMs("185");
                      setErrorRatePercent("0.2");
                      setPciCompliant(true);
                      setSecurityHeaders(true);
                      setLiveProbe(false);
                    }}
                  >
                    Healthy Gateway
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setServerUrl("http://192.168.10.45:8080/sandbox/v0/pay");
                      setTlsVersion("TLSv1.0");
                      setLatencyMs("3400");
                      setErrorRatePercent("6.5");
                      setPciCompliant(false);
                      setSecurityHeaders(false);
                      setLiveProbe(false);
                    }}
                  >
                    Violating Server
                  </Button>
                </div>
              }
            >
              <form onSubmit={handleServerSubmit} className="space-y-4">
                <Input
                  label="Payment Server URL"
                  value={serverUrl}
                  onChange={(e) => setServerUrl(e.target.value)}
                  placeholder="https://gateway.example.com/v1/pay"
                />

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                      TLS Version
                    </label>
                    <select
                      className="tp-input"
                      value={tlsVersion}
                      onChange={(e) => setTlsVersion(e.target.value)}
                    >
                      <option value="TLSv1.3">TLSv1.3</option>
                      <option value="TLSv1.2">TLSv1.2</option>
                      <option value="TLSv1.1">TLSv1.1 (Deprecated)</option>
                      <option value="TLSv1.0">TLSv1.0 (Deprecated)</option>
                    </select>
                  </div>
                  <Input
                    label="Observed Latency (ms)"
                    type="number"
                    step="any"
                    value={latencyMs}
                    onChange={(e) => setLatencyMs(e.target.value)}
                  />
                  <Input
                    label="Error Rate (%)"
                    type="number"
                    step="any"
                    value={errorRatePercent}
                    onChange={(e) => setErrorRatePercent(e.target.value)}
                  />
                </div>

                <div className="flex flex-wrap gap-6 text-sm text-textPrimary pt-1">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={pciCompliant}
                      onChange={(e) => setPciCompliant(e.target.checked)}
                    />
                    <span>PCI-DSS Compliant</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={securityHeaders}
                      onChange={(e) => setSecurityHeaders(e.target.checked)}
                    />
                    <span>Security Headers Present</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={liveProbe}
                      onChange={(e) => setLiveProbe(e.target.checked)}
                    />
                    <span>Run Live HTTP/TLS Probe</span>
                  </label>
                </div>

                <div className="pt-2 border-t border-borderDefault">
                  <Button type="submit" disabled={submitting}>
                    {submitting ? "Inspecting Server..." : "Inspect Payment Server"}
                  </Button>
                </div>
              </form>
            </Card>
          </div>

          <div>
            {serverResult ? (
              <InspectionResultPanel
                title="Server Inspection Result"
                safeScore={serverResult.safe_score}
                verdict={serverResult.verdict}
                violations={serverResult.violations}
                predictedIssues={serverResult.predicted_issues}
              />
            ) : (
              <Card title="Server Inspection Result">
                <p className="text-sm text-textSecondary">
                  Submit a payment server endpoint and telemetry to audit violations and predict future gateway or compliance issues.
                </p>
              </Card>
            )}
          </div>
        </div>
      )}

      <Card
        title="Recent QR & Server Inspections"
        subtitle={
          history
            ? `Total: ${history.summary.total_inspections} | Avg Safe Score: ${history.summary.average_safe_score.toFixed(1)}/100 | Total Violations: ${history.summary.total_violations}`
            : "Inspection audit history"
        }
      >
        {historyLoading ? (
          <LoadingState message="Loading inspection history..." />
        ) : !history || history.items.length === 0 ? (
          <EmptyState
            title="No Inspections Yet"
            description="No QR or payment server inspections have been recorded yet."
          />
        ) : (
          <Table<InspectionHistoryItem>
            columns={historyColumns}
            data={history.items}
            keyExtractor={(row) => String(row.inspection_id)}
          />
        )}
      </Card>
    </div>
  );
}
