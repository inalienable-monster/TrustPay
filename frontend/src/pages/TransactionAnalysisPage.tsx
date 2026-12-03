import { useState, type FormEvent } from "react";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { ApiError, apiClient } from "../services/apiClient";
import type { PredictResponse } from "../types/api";

const V_FEATURES = Array.from({ length: 28 }, (_, i) => `V${i + 1}`);

function buildZeroFeatures(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const v of V_FEATURES) out[v] = "0";
  return out;
}

const HIGH_RISK_PRESET: Record<string, string> = {
  ...buildZeroFeatures(),
  V1: "-2.3122",
  V2: "1.9519",
  V3: "-1.6098",
  V4: "3.9979",
  V5: "-0.5221",
  V6: "-1.4265",
  V7: "-2.5373",
  V8: "1.3916",
  V9: "-2.7700",
  V10: "-2.7722",
  V11: "3.2020",
  V12: "-2.8999",
  V14: "-4.2892",
  V16: "-1.1407",
  V17: "-2.8300",
  V18: "-0.0168",
};

const riskTone: Record<PredictResponse["risk_level"], BadgeTone> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
};

export function TransactionAnalysisPage() {
  const [merchantName, setMerchantName] = useState("Northstar Cloud Services");
  const [channel, setChannel] = useState("CARD_ONLINE");
  const [currency, setCurrency] = useState("USD");
  const [timeVal, setTimeVal] = useState("84723.5");
  const [amountVal, setAmountVal] = useState("149.62");
  const [vFeatures, setVFeatures] = useState<Record<string, string>>(buildZeroFeatures);

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<PredictResponse | null>(null);

  const loadLowPreset = () => {
    setMerchantName("Safe Coffee Roasters");
    setChannel("CARD_POS");
    setTimeVal("84723.5");
    setAmountVal("24.50");
    setVFeatures(buildZeroFeatures());
    setError(null);
  };

  const loadHighPreset = () => {
    setMerchantName("Global Digital Exchange");
    setChannel("CARD_ONLINE");
    setTimeVal("406.0");
    setAmountVal("0.00");
    setVFeatures(HIGH_RISK_PRESET);
    setError(null);
  };

  const handleReset = () => {
    setMerchantName("");
    setChannel("CARD_ONLINE");
    setCurrency("USD");
    setTimeVal("");
    setAmountVal("");
    setVFeatures(buildZeroFeatures());
    setResult(null);
    setError(null);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    const parsedTime = Number(timeVal);
    const parsedAmount = Number(amountVal);
    if (!Number.isFinite(parsedTime) || parsedTime < 0) {
      setError("Time (seconds) must be a valid number >= 0.");
      return;
    }
    if (!Number.isFinite(parsedAmount) || parsedAmount < 0) {
      setError("Amount must be a valid number >= 0.");
      return;
    }

    const payload: Record<string, unknown> = {
      merchant_name: merchantName.trim() || "General Merchant",
      channel,
      currency: currency.trim() || "USD",
      Time: parsedTime,
      Amount: parsedAmount,
    };

    for (const v of V_FEATURES) {
      const val = Number(vFeatures[v]);
      if (!Number.isFinite(val)) {
        setError(`Feature ${v} must be a valid finite number.`);
        return;
      }
      payload[v] = val;
    }

    setSubmitting(true);
    try {
      const resp = await apiClient.predictTransaction(payload);
      setResult(resp);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.details ? `${err.message}: ${err.details.join("; ")}` : err.message);
      } else {
        setError("Prediction request failed.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2">
        <Card
          title="Transaction Risk Scoring Form"
          subtitle="Submits non-sensitive numeric features to the TrustPay ML Risk Engine"
          actions={
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="secondary" size="sm" onClick={loadLowPreset}>
                Low-Risk Preset
              </Button>
              <Button type="button" variant="secondary" size="sm" onClick={loadHighPreset}>
                High-Risk Preset
              </Button>
            </div>
          }
        >
          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-5">
            {error && (
              <div className="border border-[#fecaca] bg-[#fef2f2] text-statusHigh rounded-sm p-3 text-xs font-medium">
                {error}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Input
                label="Merchant Name"
                value={merchantName}
                onChange={(e) => setMerchantName(e.target.value)}
                placeholder="Merchant name"
              />
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                  Channel
                </label>
                <select
                  className="tp-input"
                  value={channel}
                  onChange={(e) => setChannel(e.target.value)}
                >
                  <option value="CARD_ONLINE">CARD_ONLINE</option>
                  <option value="CARD_POS">CARD_POS</option>
                  <option value="BANK_TRANSFER">BANK_TRANSFER</option>
                  <option value="WALLET">WALLET</option>
                </select>
              </div>
              <Input
                label="Currency"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                placeholder="USD"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Time (Seconds Elapsed)"
                type="number"
                step="any"
                value={timeVal}
                onChange={(e) => setTimeVal(e.target.value)}
              />
              <Input
                label="Amount"
                type="number"
                step="any"
                value={amountVal}
                onChange={(e) => setAmountVal(e.target.value)}
              />
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary mb-2">
                PCA Anonymized Features (V1 – V28)
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-2">
                {V_FEATURES.map((feat) => (
                  <div key={feat}>
                    <label className="block text-[11px] font-mono text-textSecondary mb-0.5">
                      {feat}
                    </label>
                    <input
                      type="number"
                      step="any"
                      className="tp-input py-1 px-2 text-xs font-mono tabular-nums"
                      value={vFeatures[feat]}
                      onChange={(e) =>
                        setVFeatures((prev) => ({
                          ...prev,
                          [feat]: e.target.value,
                        }))
                      }
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-3 pt-2 border-t border-borderDefault">
              <Button type="submit" disabled={submitting}>
                {submitting ? "Scoring..." : "Analyze Transaction"}
              </Button>
              <Button type="button" variant="secondary" onClick={handleReset}>
                Clear / Reset
              </Button>
            </div>
          </form>
        </Card>
      </div>

      <div>
        <Card
          title="Assessment Output"
          subtitle="Decision-support signal from Random Forest"
        >
          {!result ? (
            <p className="text-sm text-textSecondary">
              Submit a transaction to view fraud probability, risk category,
              suggested action, and model limitations.
            </p>
          ) : (
            <div className="space-y-4 text-sm">
              <div className="flex items-center justify-between border-b border-borderDefault pb-3">
                <span className="text-textSecondary">Risk Category</span>
                <Badge tone={riskTone[result.risk_level]}>
                  {result.risk_level} RISK
                </Badge>
              </div>

              <div className="flex items-center justify-between border-b border-borderDefault pb-3">
                <span className="text-textSecondary">Fraud Probability</span>
                <span className="font-mono text-lg font-bold tabular-nums text-textPrimary">
                  {result.fraud_probability_percent.toFixed(2)}%
                </span>
              </div>

              <div className="flex items-center justify-between border-b border-borderDefault pb-3">
                <span className="text-textSecondary">Model Signal</span>
                <Badge tone={result.predicted_class === 1 ? "high" : "low"}>
                  {result.predicted_label}
                </Badge>
              </div>

              <div className="flex items-center justify-between border-b border-borderDefault pb-3">
                <span className="text-textSecondary">Reference ID</span>
                <span className="font-mono text-xs">{result.transaction_ref}</span>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                  Suggested Action
                </p>
                <p className="mt-1 text-xs font-medium text-textPrimary bg-subtle border border-borderDefault rounded-sm p-2.5">
                  {result.suggested_action}
                </p>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-textSecondary">
                  Model Output Limitations
                </p>
                <ul className="mt-1 space-y-1.5 text-xs text-textSecondary list-disc pl-4">
                  {result.limitations.map((lim, idx) => (
                    <li key={idx}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
