import type { ReactNode } from "react";
import { Button } from "./Button";

export function LoadingState({ message = "Loading data..." }: { message?: string }) {
  return (
    <div className="tp-card p-8 text-center">
      <p className="text-sm font-medium text-textSecondary">{message}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="tp-card p-8 text-center">
      <h3 className="text-sm font-semibold text-textPrimary">{title}</h3>
      <p className="mt-1 text-xs text-textSecondary max-w-md mx-auto">
        {description}
      </p>
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="border border-[var(--status-high-border)] bg-[var(--status-high-bg)] rounded-md p-4 flex flex-wrap items-center justify-between gap-3">
      <p className="text-sm text-statusHigh font-medium">{message}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
