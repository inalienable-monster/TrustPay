import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";

export function RiskEnginePage() {
  return (
    <div className="space-y-6">
      <Card
        title="Hybrid Risk Engine Architecture"
        subtitle="Planned for Phase 3 (ML Pipeline) & Phase 4 (Real-Time Scoring API)"
        actions={<Badge tone="accent">Architecture Ready</Badge>}
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div className="border border-borderDefault rounded-md p-4 bg-canvas">
            <h3 className="font-semibold text-textPrimary">
              1. Deterministic Rules
            </h3>
            <p className="text-textSecondary mt-1">
              Hard velocity caps, sanctions/blocklist checks, and threshold
              overrides evaluated before ML scoring.
            </p>
          </div>
          <div className="border border-borderDefault rounded-md p-4 bg-canvas">
            <h3 className="font-semibold text-textPrimary">
              2. ML Scoring Model
            </h3>
            <p className="text-textSecondary mt-1">
              Calibrated tabular classifier trained on canonical payment
              features with PR-AUC optimization.
            </p>
          </div>
          <div className="border border-borderDefault rounded-md p-4 bg-canvas">
            <h3 className="font-semibold text-textPrimary">
              3. Reason Codes
            </h3>
            <p className="text-textSecondary mt-1">
              Explainable top risk drivers mapped to human-readable analyst
              codes for auditability.
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}
