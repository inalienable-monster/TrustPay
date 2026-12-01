import { useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { apiClient } from "../services/apiClient";
import type { HealthResponse, SystemStatusResponse } from "../types/api";

export function OverviewPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [status, setStatus] = useState<SystemStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadStatus = async () => {
    setError(null);
    try {
      const [h, s] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getStatus(),
      ]);
      setHealth(h);
      setStatus(s);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to reach Flask backend."
      );
    }
  };

  useEffect(() => {
    void loadStatus();
  }, []);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            Backend Service
          </p>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-xl font-bold text-textPrimary">Flask API</span>
            <Badge tone={health?.status === "ok" ? "low" : "high"}>
              {health?.status === "ok" ? "Operational" : "Offline"}
            </Badge>
          </div>
          <p className="mt-2 text-xs font-mono text-textSecondary tabular-nums">
            {health ? health.timestamp : "No heartbeat"}
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            Active Phase
          </p>
          <div className="mt-2 text-xl font-bold text-textPrimary">Phase 1</div>
          <p className="mt-2 text-xs text-textSecondary">
            Setup &amp; Design Foundation
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            Database Layer
          </p>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-xl font-bold text-textPrimary">SQLite</span>
            <Badge tone="neutral">Phase 2</Badge>
          </div>
          <p className="mt-2 text-xs text-textSecondary">
            Schema &amp; migrations next
          </p>
        </Card>

        <Card>
          <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
            ML Risk Engine
          </p>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-xl font-bold text-textPrimary">
              scikit-learn
            </span>
            <Badge tone="neutral">Phase 3</Badge>
          </div>
          <p className="mt-2 text-xs text-textSecondary">
            Dataset &amp; scoring pipeline
          </p>
        </Card>
      </div>

      <Card
        title="Backend Communication Verification"
        subtitle="Live response from Flask /api/v1/health and /api/v1/status"
        actions={
          <Button variant="secondary" size="sm" onClick={() => void loadStatus()}>
            Refresh Status
          </Button>
        }
      >
        {error ? (
          <div className="border border-[#fecaca] bg-[#fef2f2] text-statusHigh rounded-sm p-3 text-sm">
            {error}
          </div>
        ) : status ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div className="space-y-2">
              <div className="flex justify-between border-b border-borderDefault pb-2">
                <span className="text-textSecondary">Current Phase</span>
                <span className="font-medium text-textPrimary">
                  {status.phase}
                </span>
              </div>
              <div className="flex justify-between border-b border-borderDefault pb-2">
                <span className="text-textSecondary">API Version</span>
                <span className="font-mono text-textPrimary">
                  {status.api_version}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-textSecondary">Service Name</span>
                <span className="font-mono text-textPrimary">
                  {health?.service}
                </span>
              </div>
            </div>

            <div className="space-y-2">
              {Object.entries(status.modules).map(([key, value]) => (
                <div
                  key={key}
                  className="flex justify-between border-b border-borderDefault pb-2 last:border-none last:pb-0"
                >
                  <span className="text-textSecondary capitalize">
                    {key.replace("_", " ")}
                  </span>
                  <Badge tone={value === "ready" ? "low" : "neutral"}>
                    {value}
                  </Badge>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-textSecondary">
            Loading backend status...
          </p>
        )}
      </Card>
    </div>
  );
}
