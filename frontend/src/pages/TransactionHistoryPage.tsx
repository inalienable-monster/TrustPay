import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { Table, type TableColumn } from "../components/ui/Table";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { apiClient } from "../services/apiClient";
import type { TransactionDetail, TransactionRecord } from "../types/api";

const riskTone: Record<TransactionRecord["risk_level"], BadgeTone> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
};

const PAGE_SIZE = 10;

export function TransactionHistoryPage() {
  const [search, setSearch] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [offset, setOffset] = useState(0);

  const [items, setItems] = useState<TransactionRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<TransactionDetail | null>(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await apiClient.getTransactions({
        search: search.trim() || undefined,
        risk_level: riskLevel || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        limit: PAGE_SIZE,
        offset,
      });
      setItems(resp.items);
      setTotal(resp.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions.");
    } finally {
      setLoading(false);
    }
  }, [search, riskLevel, startDate, endDate, offset]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const openDetail = async (id: number) => {
    try {
      const detail = await apiClient.getTransactionDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load details.");
    }
  };

  const columns: TableColumn<TransactionRecord>[] = [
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
      key: "channel",
      header: "Channel",
      render: (row) => (
        <span className="font-mono text-xs text-textSecondary">{row.channel}</span>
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
      render: (row) => <Badge tone={riskTone[row.risk_level]}>{row.risk_level}</Badge>,
    },
    {
      key: "actions",
      header: "Details",
      align: "right",
      render: (row) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => void openDetail(row.transaction_id)}
        >
          Inspect
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <Card
        title="Transaction History"
        subtitle="Persistent prediction records stored in TrustPay database"
        actions={
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void apiClient.downloadCsvReport()}
          >
            Export CSV
          </Button>
        }
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 mb-5 items-end">
          <Input
            label="Search"
            placeholder="TXN ref or merchant"
            value={search}
            onChange={(e) => {
              setOffset(0);
              setSearch(e.target.value);
            }}
          />
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
              Risk Filter
            </label>
            <select
              className="tp-input"
              value={riskLevel}
              onChange={(e) => {
                setOffset(0);
                setRiskLevel(e.target.value);
              }}
            >
              <option value="">All Levels</option>
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
            </select>
          </div>
          <Input
            label="Start Date"
            type="date"
            value={startDate}
            onChange={(e) => {
              setOffset(0);
              setStartDate(e.target.value);
            }}
          />
          <Input
            label="End Date"
            type="date"
            value={endDate}
            onChange={(e) => {
              setOffset(0);
              setEndDate(e.target.value);
            }}
          />
          <Button
            variant="secondary"
            onClick={() => {
              setSearch("");
              setRiskLevel("");
              setStartDate("");
              setEndDate("");
              setOffset(0);
            }}
          >
            Clear Filters
          </Button>
        </div>

        {loading ? (
          <LoadingState message="Loading transaction history..." />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadHistory()} />
        ) : items.length === 0 ? (
          <EmptyState
            title="No matching transactions"
            description="Adjust your filters or score a new transaction in Transaction Analysis."
          />
        ) : (
          <>
            <Table
              columns={columns}
              data={items}
              keyExtractor={(r) => String(r.transaction_id)}
            />
            <div className="mt-4 flex items-center justify-between text-xs text-textSecondary">
              <span className="tabular-nums">
                Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
              </span>
              <div className="flex gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                >
                  Previous
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={offset + PAGE_SIZE >= total}
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>

      {selectedDetail && (
        <Card
          title={`Transaction Detail — ${selectedDetail.transaction_ref}`}
          subtitle={`Scored at ${selectedDetail.created_at} using ${selectedDetail.model_name}`}
          actions={
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setSelectedDetail(null)}
            >
              Close
            </Button>
          }
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm mb-4">
            <div>
              <span className="text-xs text-textSecondary block">Merchant</span>
              <span className="font-medium">{selectedDetail.merchant_name}</span>
            </div>
            <div>
              <span className="text-xs text-textSecondary block">Amount</span>
              <span className="font-mono tabular-nums font-medium">
                {selectedDetail.currency} {selectedDetail.amount.toFixed(2)}
              </span>
            </div>
            <div>
              <span className="text-xs text-textSecondary block">Assessment</span>
              <Badge tone={riskTone[selectedDetail.risk_level]}>
                {selectedDetail.risk_level} ({selectedDetail.fraud_probability_percent.toFixed(2)}%)
              </Badge>
            </div>
          </div>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary mb-2">
            Suggested Action
          </p>
          <p className="text-xs bg-subtle border border-borderDefault rounded-sm p-2.5 mb-4">
            {selectedDetail.suggested_action}
          </p>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary mb-2">
            Sanitized PCA Feature Vector
          </p>
          <div className="grid grid-cols-4 sm:grid-cols-7 gap-2 text-xs font-mono">
            {Object.entries(selectedDetail.features).map(([k, v]) => (
              <div
                key={k}
                className="border border-borderDefault rounded-sm px-2 py-1 bg-canvas tabular-nums"
              >
                <span className="text-textSecondary">{k}:</span> {v.toFixed(3)}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
