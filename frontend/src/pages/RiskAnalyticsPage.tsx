import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Table, type TableColumn } from "../components/ui/Table";
import { ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { apiClient } from "../services/apiClient";
import type { ModelAnalyticsResponse, ModelComparisonEntry } from "../types/api";

const MODEL_NOTES: Record<string, string> = {
  "Random Forest":
    "Selected for production: highest F1-Score and PR-AUC with only 1 false alarm across 56,651 genuine transactions.",
  XGBoost:
    "Strongest fraud recall (caught 79/95 frauds) with high ROC-AUC, at the cost of 13 false alarms.",
  "Logistic Regression":
    "Fast linear baseline with strong ROC-AUC (0.9889), though 21 false alarms lower its precision.",
  "Decision Tree":
    "Simple single-tree baseline with interpretable rules, outperformed by ensemble methods.",
};

function formatParams(params: Record<string, unknown>): string {
  return Object.entries(params)
    .map(([k, v]) => `${k}=${String(v)}`)
    .join(", ");
}

export function RiskAnalyticsPage() {
  const [data, setData] = useState<ModelAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await apiClient.getModelAnalytics();
      setData(resp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load model analytics."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  if (loading) return <LoadingState message="Loading model evaluation metrics..." />;
  if (error) return <ErrorState message={error} onRetry={() => void loadAnalytics()} />;
  if (!data) return null;

  const { model_metadata: meta, class_distribution: cls, calibration } = data;
  const cm = meta.selected_model_test_metrics.confusion_matrix;

  const modelColumns: TableColumn<ModelComparisonEntry>[] = [
    {
      key: "name",
      header: "Model",
      render: (row) => (
        <div className="flex items-center gap-2">
          <span className="font-semibold text-textPrimary">{row.name}</span>
          {row.name === meta.selected_model ? (
            <Badge tone="accent">Selected</Badge>
          ) : (
            <Badge tone="neutral">Evaluated</Badge>
          )}
        </div>
      ),
    },
    {
      key: "thresh",
      header: "Threshold",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums">{row.tuned_threshold.toFixed(2)}</span>
      ),
    },
    {
      key: "cv_prauc",
      header: "CV PR-AUC",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums text-textSecondary">
          {row.cv_pr_auc.toFixed(4)}
        </span>
      ),
    },
    {
      key: "prauc",
      header: "Test PR-AUC",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums font-semibold">
          {row.test_metrics.pr_auc.toFixed(4)}
        </span>
      ),
    },
    {
      key: "rocauc",
      header: "ROC-AUC",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums">
          {row.test_metrics.roc_auc.toFixed(4)}
        </span>
      ),
    },
    {
      key: "prec",
      header: "Precision",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums">
          {(row.test_metrics.precision * 100).toFixed(2)}%
        </span>
      ),
    },
    {
      key: "rec",
      header: "Recall",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums">
          {(row.test_metrics.recall * 100).toFixed(2)}%
        </span>
      ),
    },
    {
      key: "f1",
      header: "F1-Score",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums font-semibold">
          {(row.test_metrics.f1 * 100).toFixed(2)}%
        </span>
      ),
    },
    {
      key: "caught",
      header: "Frauds Caught",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums text-statusLow">
          {row.test_metrics.confusion_matrix.tp}/{meta.test_set_fraud_count}
        </span>
      ),
    },
    {
      key: "fp",
      header: "False Alarms",
      align: "right",
      render: (row) => (
        <span className="font-mono tabular-nums text-statusMedium">
          {row.test_metrics.confusion_matrix.fp}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            Production Model
          </p>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-xl font-bold text-textPrimary">
              {meta.selected_model}
            </span>
            <Badge tone="accent">Active</Badge>
          </div>
          <p className="mt-1 text-xs text-textSecondary font-mono">
            Threshold: {meta.tuned_threshold}
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            F1-Score (Held-Out Test)
          </p>
          <div className="mt-2 text-2xl font-bold text-textPrimary tabular-nums">
            {(meta.selected_model_test_metrics.f1 * 100).toFixed(2)}%
          </div>
          <p className="mt-1 text-xs text-textSecondary tabular-nums">
            Precision {(meta.selected_model_test_metrics.precision * 100).toFixed(2)}% / Recall{" "}
            {(meta.selected_model_test_metrics.recall * 100).toFixed(2)}%
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            ROC-AUC &amp; PR-AUC
          </p>
          <div className="mt-2 text-2xl font-bold text-textPrimary tabular-nums">
            {meta.selected_model_test_metrics.roc_auc.toFixed(4)}
          </div>
          <p className="mt-1 text-xs text-textSecondary tabular-nums">
            PR-AUC: {meta.selected_model_test_metrics.pr_auc.toFixed(4)}
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            Calibration (ECE / Brier)
          </p>
          <div className="mt-2 text-2xl font-bold text-textPrimary tabular-nums">
            {calibration.expected_calibration_error_ece.toFixed(5)}
          </div>
          <p className="mt-1 text-xs text-textSecondary tabular-nums">
            Brier Score: {calibration.brier_score.toFixed(6)}
          </p>
        </Card>
      </div>

      <Card
        title="Detailed Model Comparison (Untouched Held-Out Test Set)"
        subtitle={`${meta.test_set_rows.toLocaleString()} test transactions (${meta.test_set_fraud_count} actual frauds) | ${meta.cv_strategy}`}
      >
        <Table
          columns={modelColumns}
          data={meta.all_models_comparison}
          keyExtractor={(r) => r.name}
        />

        <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          {meta.all_models_comparison.map((m) => {
            const isSelected = m.name === meta.selected_model;
            const f1Pct = m.test_metrics.f1 * 100;
            const prPct = m.test_metrics.pr_auc * 100;
            return (
              <div
                key={m.name}
                className={`rounded-md border p-4 bg-canvas hover:bg-hoverSurface ${
                  isSelected
                    ? "border-accentPrimary"
                    : "border-borderDefault"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-textPrimary">
                    {m.name}
                  </h3>
                  {isSelected ? (
                    <Badge tone="accent">Best Overall</Badge>
                  ) : (
                    <Badge tone="neutral">Candidate</Badge>
                  )}
                </div>

                <p className="mt-1.5 text-xs text-textSecondary">
                  {MODEL_NOTES[m.name] || "Evaluated on the held-out test set."}
                </p>

                <p className="mt-2 text-[11px] font-mono text-textMuted">
                  Params: {formatParams(m.best_params)}
                </p>

                <div className="mt-3 space-y-2 text-xs">
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-textSecondary">F1-Score</span>
                      <span className="font-mono tabular-nums font-semibold">
                        {f1Pct.toFixed(2)}%
                      </span>
                    </div>
                    <div className="h-2 w-full bg-subtle border border-borderDefault rounded-sm overflow-hidden">
                      <div
                        className="h-full bg-accentPrimary"
                        style={{ width: `${f1Pct}%` }}
                      />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-textSecondary">Test PR-AUC</span>
                      <span className="font-mono tabular-nums font-semibold">
                        {m.test_metrics.pr_auc.toFixed(4)}
                      </span>
                    </div>
                    <div className="h-2 w-full bg-subtle border border-borderDefault rounded-sm overflow-hidden">
                      <div
                        className="h-full bg-statusLow"
                        style={{ width: `${prPct}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title={`Confusion Matrix — ${meta.selected_model}`}
          subtitle="Evaluated on held-out test set without SMOTE"
        >
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="border border-[var(--status-low-border)] bg-[var(--status-low-bg)] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">
                True Negative (TN)
              </p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusLow mt-1">
                {cm.tn.toLocaleString()}
              </p>
            </div>
            <div className="border border-[var(--status-medium-border)] bg-[var(--status-medium-bg)] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">
                False Positive (FP)
              </p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusMedium mt-1">
                {cm.fp.toLocaleString()}
              </p>
            </div>
            <div className="border border-[var(--status-high-border)] bg-[var(--status-high-bg)] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">
                False Negative (FN)
              </p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusHigh mt-1">
                {cm.fn.toLocaleString()}
              </p>
            </div>
            <div className="border border-[var(--accent-subtle-border)] bg-[var(--accent-subtle-bg)] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">
                True Positive (TP)
              </p>
              <p className="text-xl font-bold font-mono tabular-nums text-accentPrimary mt-1">
                {cm.tp.toLocaleString()}
              </p>
            </div>
          </div>
        </Card>

        <Card
          title="ULB Dataset Class Distribution &amp; Top Signals"
          subtitle="Verified raw dataset statistics (284,807 transactions)"
        >
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="border border-borderDefault rounded-sm p-3 bg-canvas">
                <span className="text-xs text-textSecondary block">
                  Genuine (Class 0)
                </span>
                <span className="font-mono font-bold tabular-nums text-statusLow">
                  {cls.genuine_count.toLocaleString()} ({cls.genuine_percent}%)
                </span>
              </div>
              <div className="border border-borderDefault rounded-sm p-3 bg-canvas">
                <span className="text-xs text-textSecondary block">
                  Fraud (Class 1)
                </span>
                <span className="font-mono font-bold tabular-nums text-statusHigh">
                  {cls.fraud_count.toLocaleString()} ({cls.fraud_percent}%)
                </span>
              </div>
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary mb-2">
                Top Correlated Features (|Pearson r|)
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs font-mono">
                {data.top_correlated_features.map((f) => (
                  <div
                    key={f.feature}
                    className="border border-borderDefault rounded-sm px-2.5 py-1.5 bg-canvas tabular-nums"
                  >
                    <span className="font-semibold">{f.feature}:</span>{" "}
                    {f.pearson_r_with_class.toFixed(3)}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
