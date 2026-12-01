import type { ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";

interface AppLayoutProps {
  title: string;
  subtitle?: string;
  apiHealthy: boolean | null;
  children: ReactNode;
}

export function AppLayout({
  title,
  subtitle,
  apiHealthy,
  children,
}: AppLayoutProps) {
  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-canvas text-textPrimary">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header title={title} subtitle={subtitle} apiHealthy={apiHealthy} />
        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
