import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation } from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import { OverviewPage } from "./pages/OverviewPage";
import { TransactionsPage } from "./pages/TransactionsPage";
import { RiskEnginePage } from "./pages/RiskEnginePage";
import { DesignSystemPage } from "./pages/DesignSystemPage";
import { apiClient } from "./services/apiClient";

const routeMeta: Record<string, { title: string; subtitle: string }> = {
  "/": {
    title: "System Overview",
    subtitle: "Environment readiness and backend connectivity",
  },
  "/transactions": {
    title: "Transactions",
    subtitle: "Monitoring queue and analyst review foundation",
  },
  "/risk-engine": {
    title: "Risk Engine",
    subtitle: "Hybrid rule and ML scoring architecture",
  },
  "/design-system": {
    title: "Design System",
    subtitle: "Tokens, typography, and static component library",
  },
};

function AppShell() {
  const location = useLocation();
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .getHealth()
      .then((res) => {
        if (active) setApiHealthy(res.status === "ok");
      })
      .catch(() => {
        if (active) setApiHealthy(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const meta = routeMeta[location.pathname] ?? routeMeta["/"];

  return (
    <AppLayout
      title={meta.title}
      subtitle={meta.subtitle}
      apiHealthy={apiHealthy}
    >
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/transactions" element={<TransactionsPage />} />
        <Route path="/risk-engine" element={<RiskEnginePage />} />
        <Route path="/design-system" element={<DesignSystemPage />} />
      </Routes>
    </AppLayout>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}

export default App;
