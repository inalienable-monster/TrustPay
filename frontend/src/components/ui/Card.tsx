import type { ReactNode } from "react";

interface CardProps {
  title?: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Card({
  title,
  subtitle,
  actions,
  children,
  className = "",
}: CardProps) {
  return (
    <section className={`tp-card ${className}`}>
      {(title || subtitle || actions) && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-borderDefault px-5 py-3.5">
          <div>
            {title && (
              <h2 className="text-sm font-semibold text-textPrimary">{title}</h2>
            )}
            {subtitle && (
              <p className="text-xs text-textSecondary mt-0.5">{subtitle}</p>
            )}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}
