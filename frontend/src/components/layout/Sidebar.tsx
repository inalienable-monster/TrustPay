import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  ArrowLeftRight,
  ShieldAlert,
  SlidersHorizontal,
  ShieldCheck,
} from "lucide-react";

const navItems = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { to: "/risk-engine", label: "Risk Engine", icon: ShieldAlert },
  { to: "/design-system", label: "Design System", icon: SlidersHorizontal },
];

export function Sidebar() {
  return (
    <aside className="w-60 shrink-0 border-r border-borderDefault bg-surface flex flex-col">
      <div className="h-14 px-5 border-b border-borderDefault flex items-center gap-2.5">
        <ShieldCheck className="w-5 h-5 text-accentPrimary" />
        <div>
          <span className="text-sm font-bold tracking-tight text-textPrimary block leading-none">
            TrustPay
          </span>
          <span className="text-[11px] text-textSecondary">
            Risk &amp; Trust Console
          </span>
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-1" aria-label="Primary Navigation">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-sm text-sm font-medium border ${
                  isActive
                    ? "bg-[#eff6ff] text-accentPrimary border-[#bfdbfe]"
                    : "text-textSecondary border-transparent hover:bg-subtle hover:text-textPrimary"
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
        <div className="font-semibold text-textPrimary">Phase 1 Foundation</div>
        <div className="mt-0.5">Institutional Light Theme</div>
      </div>
    </aside>
  );
}
