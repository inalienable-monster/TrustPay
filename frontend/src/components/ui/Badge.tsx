import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "low" | "medium" | "high" | "accent";

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const toneClasses: Record<BadgeTone, string> = {
  neutral: "bg-subtle text-textSecondary border-borderDefault",
  low: "bg-[var(--status-low-bg)] text-statusLow border-[var(--status-low-border)]",
  medium:
    "bg-[var(--status-medium-bg)] text-statusMedium border-[var(--status-medium-border)]",
  high: "bg-[var(--status-high-bg)] text-statusHigh border-[var(--status-high-border)]",
  accent:
    "bg-[var(--accent-subtle-bg)] text-accentPrimary border-[var(--accent-subtle-border)]",
};

export function Badge({
  tone = "neutral",
  children,
  className = "",
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-sm border px-2 py-0.5 text-xs font-medium ${toneClasses[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
