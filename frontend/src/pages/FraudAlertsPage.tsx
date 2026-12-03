import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { Input } from "../components/ui/Input";
import { Table, type TableColumn } from "../components/ui/Table";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { apiClient } from "../services/apiClient";
import type { AlertStatus, FraudAlertItem } from "../types/api";

const statusTone: Record<AlertStatus, BadgeTone> = {
  OPEN: "high",
  IN_REVIEW: "medium",
  APPROVED: "low",
  ESCALATED: "high",
  DISMISSED: "neutral",
};

export function FraudAlertsPage() {
  const [statusFilter, setStatusFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [alerts, setAlerts] = useState<FraudAlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedAlert, setSelectedAlert] = useState<FraudAlertItem | null>(null);
  const [reviewStatus, setReviewStatus] = useState<AlertStatus>("APPROVED");
  const [reviewNotes, setReviewNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const loadAlerts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await apiClient.getAlerts({
        status: statusFilter || undefined,
        risk_level: riskFilter || undefined,
      });
      setAlerts(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load fraud alerts.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, riskFilter]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts]);

  const handleReviewSubmit = async () => {
    if (!selectedAlert) return;
    setSaving(true);
    try {
      await apiClient.reviewAlert(selectedAlert.alert_id, {
        status: reviewStatus,
        review_notes: reviewNotes.trim(),
      });
      setSelectedAlert(null);
      setReviewNotes("");
      await loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update alert.");
    } finally {
      setSaving(false);
    }
  };

  const columns: TableColumn<FraudAlertItem>[] = [
    {
      key: "id",
      header: "Alert",
      render: (row) => <span className="font-mono text-xs">#{row.alert_id}</span>,
    },
    {
      key: "ref",
      header: "Transaction",
      render: (row) => (
        <div>
          <span className="font-mono text-xs font-medium block">
            {row.transaction_ref}
          </span>
          <span className="text-xs text-textSecondary">{row.merchant_name}</span>
        </div>
      ),
    },
    {
      key: "amount",
      header: "Amount",
      align: "right",
      render: (row) => (
        <span className="tabular-nums font-medium">
          ${row.amount.toFixed(2)}
        </span>
      ),
    },
    {
      key: "prob",
      header: "Fraud Prob.",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums">
          {row.fraud_probability_percent.toFixed(2)}%
        </span>
      ),
    },
    {
      key: "risk",
      header: "Risk",
      render: (row) => (
        <Badge tone={row.risk_level === "HIGH" ? "high" : "medium"}>
          {row.risk_level}
        </Badge>
      ),
    },
    {
      key: "status",
      header: "Review Status",
      render: (row) => <Badge tone={statusTone[row.status]}>{row.status}</Badge>,
    },
    {
      key: "action",
      header: "Action",
      align: "right",
      render: (row) => (
        <Button
          size="sm"
          variant="secondary"
          onClick={() => {
            setSelectedAlert(row);
            setReviewStatus(row.status === "OPEN" ? "APPROVED" : row.status);
            setReviewNotes(row.review_notes || "");
          }}
        >
          Review
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <Card
        title="Fraud Alerts Queue"
        subtitle="Medium and High-risk transactions flagged for analyst review"
      >
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-5 items-end">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
              Status Filter
            </label>
            <select
              className="tp-input"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="OPEN">OPEN</option>
              <option value="IN_REVIEW">IN_REVIEW</option>
              <option value="APPROVED">APPROVED</option>
              <option value="ESCALATED">ESCALATED</option>
              <option value="DISMISSED">DISMISSED</option>
            </select>
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
              Risk Filter
            </label>
            <select
              className="tp-input"
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
            >
              <option value="">All Alert Risks</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
            </select>
          </div>
          <Button
            variant="secondary"
            onClick={() => {
              setStatusFilter("");
              setRiskFilter("");
            }}
          >
            Reset Filters
          </Button>
        </div>

        {loading ? (
          <LoadingState message="Loading fraud alerts..." />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadAlerts()} />
        ) : alerts.length === 0 ? (
          <EmptyState
            title="No fraud alerts found"
            description="Alerts are automatically generated when transactions score in the Medium (>30%) or High (>70%) risk bands."
          />
        ) : (
          <Table
            columns={columns}
            data={alerts}
            keyExtractor={(r) => String(r.alert_id)}
          />
        )}
      </Card>

      {selectedAlert && (
        <Card
          title={`Review Alert #${selectedAlert.alert_id} (${selectedAlert.transaction_ref})`}
          subtitle={`Merchant: ${selectedAlert.merchant_name} | Probability: ${selectedAlert.fraud_probability_percent.toFixed(2)}%`}
          actions={
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setSelectedAlert(null)}
            >
              Cancel
            </Button>
          }
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                Mark Review Status
              </label>
              <select
                className="tp-input"
                value={reviewStatus}
                onChange={(e) => setReviewStatus(e.target.value as AlertStatus)}
              >
                <option value="IN_REVIEW">IN_REVIEW</option>
                <option value="APPROVED">APPROVED (Mark Safe)</option>
                <option value="ESCALATED">ESCALATED (Confirm Fraud)</option>
                <option value="DISMISSED">DISMISSED</option>
              </select>
            </div>
            <Input
              label="Analyst Review Notes"
              placeholder="Document verification outcome..."
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
            />
          </div>
          <Button
            variant="primary"
            disabled={saving}
            onClick={() => void handleReviewSubmit()}
          >
            {saving ? "Saving Decision..." : "Mark as Reviewed"}
          </Button>
        </Card>
      )}
    </div>
  );
}
