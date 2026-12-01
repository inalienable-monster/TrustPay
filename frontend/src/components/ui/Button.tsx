import type { ButtonHTMLAttributes, ReactNode } from "react";

type ButtonVariant = "primary" | "secondary" | "danger" | "ghost";
type ButtonSize = "sm" | "md";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  children: ReactNode;
}

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    "bg-accentPrimary text-white border border-accentPrimary hover:bg-accentHover",
  secondary:
    "bg-surface text-textPrimary border border-borderStrong hover:bg-subtle",
  danger:
    "bg-statusHigh text-white border border-statusHigh hover:opacity-90",
  ghost:
    "bg-transparent text-textSecondary border border-transparent hover:bg-subtle hover:text-textPrimary",
};

const sizeClasses: Record<ButtonSize, string> = {
  sm: "px-3 py-1.5 text-xs font-medium",
  md: "px-4 py-2 text-sm font-medium",
};

export function Button({
  variant = "primary",
  size = "md",
  className = "",
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-accentPrimary disabled:opacity-50 disabled:cursor-not-allowed ${variantClasses[variant]} ${sizeClasses[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
