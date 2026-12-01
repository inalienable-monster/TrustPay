import { Badge } from "../ui/Badge";

interface HeaderProps {
  title: string;
  subtitle?: string;
  apiHealthy: boolean | null;
}

export function Header({ title, subtitle, apiHealthy }: HeaderProps) {
  return (
    <header className="h-14 bg-surface border-b border-borderDefault px-6 flex items-center justify-between gap-4">
      <div>
        <h1 className="text-base font-semibold text-textPrimary leading-tight">
          {title}
        </h1>
        {subtitle && (
          <p className="text-xs text-textSecondary leading-tight">{subtitle}</p>
        )}
      </div>

      <div className="flex items-center gap-3">
        <span className="text-xs text-textSecondary hidden sm:inline">
          Flask API:
        </span>
        {apiHealthy === null ? (
          <Badge tone="neutral">Checking</Badge>
        ) : apiHealthy ? (
          <Badge tone="low">Connected</Badge>
        ) : (
          <Badge tone="high">Offline</Badge>
        )}
      </div>
    </header>
  );
}
