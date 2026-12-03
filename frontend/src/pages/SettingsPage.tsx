import { useEffect, useState } from "react";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { useAuth } from "../context/AuthContext";
import { apiClient } from "../services/apiClient";
import type { SystemStatusResponse } from "../types/api";

export function SettingsPage() {
  const { user, logout } = useAuth();
  const [status, setStatus] = useState<SystemStatusResponse | null>(null);
  const [defaultPageSize, setDefaultPageSize] = useState(
    () => localStorage.getItem("trustpay_page_size") || "10"
  );
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .getStatus()
      .then(setStatus)
      .catch(() => setStatus(null));
  }, []);

  const savePreferences = () => {
    localStorage.setItem("trustpay_page_size", defaultPageSize);
    setSavedMsg("Account preferences saved locally.");
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Card title="Admin Profile" subtitle="Authenticated session identity">
        {user && (
          <div className="space-y-3 text-sm">
            <div className="flex justify-between border-b border-borderDefault pb-2">
              <span className="text-textSecondary">Username</span>
              <span className="font-mono font-medium">{user.username}</span>
            </div>
            <div className="flex justify-between border-b border-borderDefault pb-2">
              <span className="text-textSecondary">Email</span>
              <span className="font-mono">{user.email}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Role</span>
              <Badge tone="accent">{user.role.toUpperCase()}</Badge>
            </div>
          </div>
        )}
      </Card>

      <Card title="Account Preferences" subtitle="Console display preferences">
        <div className="space-y-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
              Default Table Page Size
            </label>
            <select
              className="tp-input"
              value={defaultPageSize}
              onChange={(e) => setDefaultPageSize(e.target.value)}
            >
              <option value="10">10 rows</option>
              <option value="25">25 rows</option>
              <option value="50">50 rows</option>
            </select>
          </div>
          {savedMsg && (
            <p className="text-xs text-statusLow font-medium">{savedMsg}</p>
          )}
          <Button variant="primary" size="sm" onClick={savePreferences}>
            Save Preferences
          </Button>
        </div>
      </Card>

      <Card title="Application Information" subtitle="Live backend & ML runtime status">
        {status ? (
          <div className="space-y-2.5 text-sm">
            <div className="flex justify-between border-b border-borderDefault pb-2">
              <span className="text-textSecondary">API Version</span>
              <span className="font-mono">{status.api_version}</span>
            </div>
            <div className="flex justify-between border-b border-borderDefault pb-2">
              <span className="text-textSecondary">Database Dialect</span>
              <Badge tone="neutral">{status.database_dialect.toUpperCase()}</Badge>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">ML &amp; Risk Engine</span>
              <Badge tone="low">{status.modules.risk_scoring}</Badge>
            </div>
          </div>
        ) : (
          <p className="text-sm text-textSecondary">Loading application info...</p>
        )}
      </Card>

      <Card title="Session Management" subtitle="Manage your active authentication token">
        <p className="text-xs text-textSecondary mb-4">
          Signing out revokes your current Bearer token on the Flask backend
          (`revoked_tokens`) and clears local session storage.
        </p>
        <Button variant="danger" onClick={() => void logout()}>
          Sign Out &amp; Revoke Session
        </Button>
      </Card>
    </div>
  );
}
