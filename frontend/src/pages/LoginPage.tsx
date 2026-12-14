import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../services/apiClient";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmedUser = username.trim();
    if (!trimmedUser) {
      setError("Please enter your username or email.");
      return;
    }
    if (!password || password.length < 4) {
      setError("Please enter your password (minimum 4 characters).");
      return;
    }

    setSubmitting(true);
    try {
      await login(trimmedUser, password);
      navigate("/", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to reach TrustPay authentication service.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-5">
        <div className="flex items-center gap-3 justify-center">
          <ShieldCheck className="w-7 h-7 text-accentPrimary" />
          <div>
            <h1 className="text-xl font-bold text-textPrimary leading-none">
              TrustPay
            </h1>
            <p className="text-xs text-textSecondary mt-1">
              Payment Risk &amp; Fraud Decision Console
            </p>
          </div>
        </div>

        <Card
          title="Sign in to TrustPay"
          subtitle="Authorized risk analysts and administrators only"
        >
          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
            {error && (
              <div className="border border-[var(--status-high-border)] bg-[var(--status-high-bg)] text-statusHigh rounded-sm p-3 text-xs font-medium">
                {error}
              </div>
            )}

            <Input
              label="Username or Email"
              name="username"
              type="text"
              autoComplete="username"
              placeholder="admin or admin@trustpay.local"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />

            <Input
              label="Password"
              name="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <Button
              type="submit"
              variant="primary"
              className="w-full"
              disabled={submitting}
            >
              {submitting ? "Signing in..." : "Sign In"}
            </Button>
          </form>
        </Card>

        <p className="text-center text-xs text-textSecondary">
          Decision-support platform. Predictions never auto-decline live payments.
        </p>
      </div>
    </div>
  );
}
