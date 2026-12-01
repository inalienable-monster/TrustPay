import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Badge } from "../components/ui/Badge";

const tokens = [
  { name: "--bg-canvas", hex: "#F8FAFC" },
  { name: "--bg-surface", hex: "#FFFFFF" },
  { name: "--bg-subtle", hex: "#F1F5F9" },
  { name: "--border-default", hex: "#E2E8F0" },
  { name: "--text-primary", hex: "#0F172A" },
  { name: "--accent-primary", hex: "#1D4ED8" },
  { name: "--status-low", hex: "#15803D" },
  { name: "--status-medium", hex: "#B45309" },
  { name: "--status-high", hex: "#B91C1C" },
];

export function DesignSystemPage() {
  return (
    <div className="space-y-6">
      <Card
        title="TrustPay Design System"
        subtitle="Institutional Light Theme — Strict No-Glow / No-Animation Compliance"
        actions={<Badge tone="accent">v1.0</Badge>}
      >
        <p className="text-sm text-textSecondary">
          All UI components enforce flat 1px structural borders, high-contrast
          typography, tabular numerals, zero box-shadow glows, and zero CSS
          animations or transitions.
        </p>
      </Card>

      <Card title="Color Tokens">
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
          {tokens.map((t) => (
            <div
              key={t.name}
              className="border border-borderDefault rounded-sm p-2.5 bg-surface"
            >
              <div
                className="h-8 w-full rounded-sm border border-borderDefault"
                style={{ backgroundColor: t.hex }}
              />
              <div className="mt-2 font-mono text-xs text-textPrimary">
                {t.hex}
              </div>
              <div className="font-mono text-[11px] text-textSecondary">
                {t.name}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card title="Buttons & Status Badges">
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <Button variant="primary">Primary Action</Button>
              <Button variant="secondary">Secondary</Button>
              <Button variant="danger">Block Transaction</Button>
              <Button variant="ghost">Ghost</Button>
            </div>
            <div className="flex flex-wrap gap-2 pt-2 border-t border-borderDefault">
              <Badge tone="neutral">Neutral</Badge>
              <Badge tone="accent">Accent</Badge>
              <Badge tone="low">LOW / APPROVE</Badge>
              <Badge tone="medium">MEDIUM / REVIEW</Badge>
              <Badge tone="high">HIGH / BLOCK</Badge>
            </div>
          </div>
        </Card>

        <Card title="Form Inputs">
          <div className="space-y-4">
            <Input
              label="Transaction Amount (USD)"
              placeholder="0.00"
              helperText="Tabular numerals enabled for currency entry."
            />
            <Input
              label="Merchant ID"
              defaultValue="MRC-10294"
              error="Example validation error message."
            />
          </div>
        </Card>
      </div>
    </div>
  );
}
