import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Table, type TableColumn } from "../components/ui/Table";
import { ErrorState, LoadingState } from "../components/ui/StateBlocks";
import { apiClient } from "../services/apiClient";
import type { ModelAnalyticsResponse, ModelComparisonEntry } from "../types/api";

const modelColumns: TableColumn<ModelComparisonEntry>[] = [
  {
    key: "name",
    header: "Model",
    render: (row) => <span className="font-semibold">{row.name}</span>,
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
    key: "prauc",
    header: "PR-AUC",
    align: "right",
    render: (row) => (
      <span className="font-mono tabular-nums">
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
];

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
      setError(err instanceof Error ? err.message : "Failed to load model analytics.");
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
        title="Model Comparison (Untouched Held-Out Test Set)"
        subtitle={`${meta.test_set_rows.toLocaleString()} test transactions (${meta.test_set_fraud_count} fraud) | ${meta.cv_strategy}`}
      >
        <Table
          columns={modelColumns}
          data={meta.all_models_comparison}
          keyExtractor={(r) => r.name}
        />
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card
          title={`Confusion Matrix — ${meta.selected_model}`}
          subtitle="Evaluated on held-out test set without SMOTE"
        >
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="border border-borderDefault bg-[#f0fdf4] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">True Negative (TN)</p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusLow mt-1">
                {cm.tn.toLocaleString()}
              </p>
            </div>
            <div className="border border-borderDefault bg-[#fffbeb] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">False Positive (FP)</p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusMedium mt-1">
                {cm.fp.toLocaleString()}
              </p>
            </div>
            <div className="border border-borderDefault bg-[#fef2f2] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">False Negative (FN)</p>
              <p className="text-xl font-bold font-mono tabular-nums text-statusHigh mt-1">
                {cm.fn.toLocaleString()}
              </p>
            </div>
            <div className="border border-borderDefault bg-[#eff6ff] rounded-sm p-4">
              <p className="text-xs text-textSecondary uppercase">True Positive (TP)</p>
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
                <span className="text-xs text-textSecondary block">Genuine (Class 0)</span>
                <span className="font-mono font-bold tabular-nums text-statusLow">
                  {cls.genuine_count.toLocaleString()} ({cls.genuine_percent}%)
                </span>
              </div>
              <div className="border border-borderDefault rounded-sm p-3 bg-canvas">
                <span className="text-xs text-textSecondary block">Fraud (Class 1)</span>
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
