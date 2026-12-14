import { Menu, LogOut, Sun, Moon, Monitor } from "lucide-react";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";

interface HeaderProps {
  title: string;
  subtitle?: string;
  apiHealthy: boolean | null;
  onOpenMobileMenu: () => void;
}

export function Header({
  title,
  subtitle,
  apiHealthy,
  onOpenMobileMenu,
}: HeaderProps) {
  const { user, logout } = useAuth();
  const { mode, cycleMode } = useTheme();

  const ThemeIcon = mode === "light" ? Sun : mode === "dark" ? Moon : Monitor;
  const themeLabel =
    mode === "light" ? "Light" : mode === "dark" ? "Dark" : "System";

  return (
    <header className="h-14 bg-surface border-b border-borderDefault px-4 md:px-6 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="md:hidden p-1.5 border border-borderDefault rounded-sm text-textSecondary hover:bg-hoverSurface hover:text-textPrimary"
          aria-label="Open navigation"
        >
          <Menu className="w-4 h-4" />
        </button>
        <div className="min-w-0">
          <h1 className="text-base font-bold text-textPrimary leading-tight truncate">
            {title}
          </h1>
          {subtitle && (
            <p className="text-xs text-textSecondary leading-tight truncate hidden sm:block">
              {subtitle}
            </p>
          )}
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        <Button
          variant="secondary"
          size="sm"
          onClick={cycleMode}
          title={`Theme: ${themeLabel} (click to switch)`}
        >
          <ThemeIcon className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">{themeLabel}</span>
        </Button>

        {apiHealthy === null ? (
          <Badge tone="neutral">API: Checking</Badge>
        ) : apiHealthy ? (
          <Badge tone="low">API: Connected</Badge>
        ) : (
          <Badge tone="high">API: Offline</Badge>
        )}

        {user && (
          <div className="flex items-center gap-2 pl-2 border-l border-borderDefault">
            <span className="text-xs font-medium text-textPrimary hidden sm:inline">
              {user.username}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => void logout()}
              title="Sign out"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </Button>
          </div>
        )}
      </div>
    </header>
  );
}
