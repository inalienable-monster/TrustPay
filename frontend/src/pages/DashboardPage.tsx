import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { Table, type TableColumn } from "../components/ui/Table";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { apiClient } from "../services/apiClient";
import type { DashboardAnalytics, TransactionRecord } from "../types/api";

const riskTone: Record<TransactionRecord["risk_level"], BadgeTone> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
};

const recentColumns: TableColumn<TransactionRecord>[] = [
  {
    key: "ref",
    header: "Reference",
    render: (row) => (
      <span className="font-mono text-xs font-medium">{row.transaction_ref}</span>
    ),
  },
  {
    key: "merchant",
    header: "Merchant",
    render: (row) => row.merchant_name,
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
    header: "Safe Score",
    align: "right",
    render: (row) => (
      <span className="font-mono tabular-nums">
        {(row.safe_payment_score ?? Math.max(0, 100 - row.fraud_probability_percent)).toFixed(1)}/100
      </span>
    ),
  },
  {
    key: "risk",
    header: "Risk Level",
    render: (row) => <Badge tone={riskTone[row.risk_level]}>{row.risk_level}</Badge>,
  },
];

export function DashboardPage() {
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [analytics, setAnalytics] = useState<DashboardAnalytics | null>(null);
  const [recentTx, setRecentTx] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, txResp] = await Promise.all([
        apiClient.getDashboard({
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        }),
        apiClient.getTransactions({
          start_date: startDate || undefined,
          end_date: endDate || undefined,
          limit: 6,
          offset: 0,
        }),
      ]);
      setAnalytics(dash);
      setRecentTx(txResp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const total = analytics?.total_transactions ?? 0;
  const maxDaily = Math.max(
    1,
    ...(analytics?.daily_series.map((d) => d.total) ?? [1])
  );

  return (
    <div className="space-y-6">
      <Card title="Date Filter">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <Input
            label="Start Date"
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <Input
            label="End Date"
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
          <div className="flex gap-2">
            <Button variant="primary" onClick={() => void loadDashboard()}>
              Apply
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                setStartDate("");
                setEndDate("");
              }}
            >
              Reset
            </Button>
          </div>
        </div>
      </Card>

      {loading ? (
        <LoadingState message="Loading live dashboard metrics..." />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void loadDashboard()} />
      ) : analytics ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                Total Transactions
              </p>
              <div className="mt-2 text-2xl font-bold text-textPrimary tabular-nums">
                {analytics.total_transactions.toLocaleString()}
              </div>
              <p className="mt-1 text-xs text-textSecondary tabular-nums">
                Volume: ${analytics.total_volume_amount.toLocaleString()}
              </p>
            </Card>

            <Card>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                Genuine Transactions
              </p>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-2xl font-bold text-statusLow tabular-nums">
                  {analytics.genuine_count.toLocaleString()}
                </span>
                <Badge tone="low">GENUINE</Badge>
              </div>
              <p className="mt-1 text-xs text-textSecondary tabular-nums">
                {total > 0
                  ? `${((analytics.genuine_count / total) * 100).toFixed(1)}% of scored`
                  : "No scored transactions yet"}
              </p>
            </Card>

            <Card>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                Fraud Signals
              </p>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-2xl font-bold text-statusHigh tabular-nums">
                  {analytics.fraud_count.toLocaleString()}
                </span>
                <Badge tone="high">FRAUD</Badge>
              </div>
              <p className="mt-1 text-xs text-textSecondary tabular-nums">
                Avg Prob: {analytics.average_fraud_probability_percent.toFixed(2)}%
              </p>
            </Card>

            <Card>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                High-Risk Transactions
              </p>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-2xl font-bold text-statusHigh tabular-nums">
                  {analytics.risk_distribution.HIGH.toLocaleString()}
                </span>
                <Badge tone="medium">
                  Open Alerts: {analytics.alerts.open_alerts_count}
                </Badge>
              </div>
              <p className="mt-1 text-xs text-textSecondary">
                Threshold &gt; 70% probability
              </p>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card
              title="Fraud & Risk Category Distribution"
              subtitle="Live breakdown across scored transactions"
            >
              {total === 0 ? (
                <p className="text-sm text-textSecondary">
                  Score transactions in Transaction Analysis to populate distributions.
                </p>
              ) : (
                <div className="space-y-4 text-sm">
                  <div>
                    <div className="flex justify-between text-xs font-medium mb-1">
                      <span>Genuine vs Fraud Signal</span>
                      <span className="tabular-nums">
                        {analytics.genuine_count} Genuine / {analytics.fraud_count} Fraud
                      </span>
                    </div>
                    <div className="h-3 w-full bg-subtle border border-borderDefault rounded-sm overflow-hidden flex">
                      <div
                        className="bg-statusLow h-full"
                        style={{
                          width: `${(analytics.genuine_count / total) * 100}%`,
                        }}
                      />
                      <div
                        className="bg-statusHigh h-full"
                        style={{
                          width: `${(analytics.fraud_count / total) * 100}%`,
                        }}
                      />
                    </div>
                  </div>

                  {(
                    [
                      ["LOW (0-30%)", analytics.risk_distribution.LOW, "bg-statusLow"],
                      ["MEDIUM (>30-70%)", analytics.risk_distribution.MEDIUM, "bg-statusMedium"],
                      ["HIGH (>70%)", analytics.risk_distribution.HIGH, "bg-statusHigh"],
                    ] as const
                  ).map(([label, count, barColor]) => (
                    <div key={label}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-textSecondary">{label}</span>
                        <span className="font-mono tabular-nums font-medium">
                          {count} ({((count / total) * 100).toFixed(1)}%)
                        </span>
                      </div>
                      <div className="h-2.5 w-full bg-subtle border border-borderDefault rounded-sm overflow-hidden">
                        <div
                          className={`${barColor} h-full`}
                          style={{ width: `${(count / total) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card
              title="Daily Transaction Volume"
              subtitle="Scored transactions grouped by UTC date"
            >
              {analytics.daily_series.length === 0 ? (
                <p className="text-sm text-textSecondary">
                  No daily transaction records in the selected range.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {analytics.daily_series.map((day) => (
                    <div key={day.date} className="flex items-center gap-3 text-xs">
                      <span className="font-mono text-textSecondary w-24 shrink-0">
                        {day.date}
                      </span>
                      <div className="flex-1 h-4 bg-subtle border border-borderDefault rounded-sm overflow-hidden flex">
                        <div
                          className="bg-accentPrimary h-full"
                          style={{ width: `${(day.total / maxDaily) * 100}%` }}
                        />
                      </div>
                      <span className="font-mono tabular-nums w-20 text-right">
                        {day.total} ({day.high_risk} high)
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          <Card
            title="Recent Scored Transactions"
            actions={
              <Link to="/analysis">
                <Button size="sm">Analyze Transaction</Button>
              </Link>
            }
          >
            {recentTx.length === 0 ? (
              <EmptyState
                title="No transactions recorded yet"
                description="Submit a transaction in Transaction Analysis to see live risk scores here."
                action={
                  <Link to="/analysis">
                    <Button size="sm">Go to Transaction Analysis</Button>
                  </Link>
                }
              />
            ) : (
              <Table
                columns={recentColumns}
                data={recentTx}
                keyExtractor={(r) => String(r.transaction_id)}
              />
            )}
          </Card>
        </>
      ) : null}
    </div>
  );
}
