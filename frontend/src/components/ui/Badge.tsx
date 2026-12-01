import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "low" | "medium" | "high" | "accent";

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const toneClasses: Record<BadgeTone, string> = {
  neutral: "bg-subtle text-textSecondary border-borderDefault",
  low: "bg-[#f0fdf4] text-statusLow border-[#bbf7d0]",
  medium: "bg-[#fffbeb] text-statusMedium border-[#fde68a]",
  high: "bg-[#fef2f2] text-statusHigh border-[#fecaca]",
  accent: "bg-[#eff6ff] text-accentPrimary border-[#bfdbfe]",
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
