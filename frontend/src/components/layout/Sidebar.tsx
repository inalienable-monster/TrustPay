import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  ScanSearch,
  ArrowLeftRight,
  ShieldAlert,
  BarChart3,
  QrCode,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/analysis", label: "Transaction Analysis", icon: ScanSearch },
  { to: "/transactions", label: "Transaction History", icon: ArrowLeftRight },
  { to: "/alerts", label: "Fraud Alerts", icon: ShieldAlert },
  { to: "/analytics", label: "Risk Analytics", icon: BarChart3 },
  { to: "/inspector", label: "QR & Server Inspector", icon: QrCode },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface SidebarProps {
  mobileOpen: boolean;
  onClose: () => void;
}

export function Sidebar({ mobileOpen, onClose }: SidebarProps) {
  return (
    <aside
      className={`${
        mobileOpen ? "fixed inset-y-0 left-0 z-40 flex" : "hidden md:flex"
      } w-64 shrink-0 border-r border-borderDefault bg-surface flex-col`}
    >
      <div className="h-14 px-5 border-b border-borderDefault flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="w-5 h-5 text-accentPrimary" />
          <div>
            <span className="font-display text-sm font-bold tracking-tight text-textPrimary block leading-none">
              TrustPay
            </span>
            <span className="text-[11px] text-textSecondary">
              Fraud &amp; Risk Console
            </span>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="md:hidden p-1 text-textSecondary hover:text-textPrimary"
          aria-label="Close navigation"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <nav className="flex-1 p-3 space-y-1" aria-label="Primary Navigation">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-sm text-sm font-medium border ${
                  isActive
                    ? "bg-accentSubtleBg text-accentPrimary border-accentSubtleBorder"
                    : "text-textSecondary border-transparent hover:bg-hoverSurface hover:text-textPrimary"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-borderDefault text-xs text-textSecondary">
        <div className="font-semibold text-textPrimary">Decision-Support Mode</div>
        <div className="mt-0.5">Auto-decline disabled</div>
      </div>
    </aside>
  );
}
