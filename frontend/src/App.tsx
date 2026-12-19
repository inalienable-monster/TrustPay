import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import { LoadingState } from "./components/ui/StateBlocks";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { DashboardPage } from "./pages/DashboardPage";
import { FraudAlertsPage } from "./pages/FraudAlertsPage";
import { LoginPage } from "./pages/LoginPage";
import { RiskAnalyticsPage } from "./pages/RiskAnalyticsPage";
import { SecurityInspectorPage } from "./pages/SecurityInspectorPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TransactionAnalysisPage } from "./pages/TransactionAnalysisPage";
import { TransactionHistoryPage } from "./pages/TransactionHistoryPage";
import { apiClient } from "./services/apiClient";

const routeMeta: Record<string, { title: string; subtitle: string }> = {
  "/": {
    title: "Dashboard",
    subtitle: "Live transaction monitoring, distributions, and daily volume",
  },
  "/analysis": {
    title: "Transaction Analysis",
    subtitle: "Real-time fraud scoring and decision-support assessment",
  },
  "/transactions": {
    title: "Transaction History",
    subtitle: "Searchable, paginated prediction archive and detail inspector",
  },
  "/alerts": {
    title: "Fraud Alerts",
    subtitle: "Medium and High-risk queue for analyst review",
  },
  "/analytics": {
    title: "Risk Analytics",
    subtitle: "Model comparison, confusion matrix, ROC-AUC, and calibration",
  },
  "/inspector": {
    title: "QR & Server Inspector",
    subtitle: "Violation detection and predictive risk forecasting for QR and payment servers",
  },
  "/settings": {
    title: "Settings",
    subtitle: "Admin profile, preferences, and session management",
  },
};

function ProtectedShell() {
  const { user, loading } = useAuth();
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

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center p-6">
        <LoadingState message="Verifying TrustPay session..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const meta = routeMeta[location.pathname] ?? routeMeta["/"];

  return (
    <AppLayout
      title={meta.title}
      subtitle={meta.subtitle}
      apiHealthy={apiHealthy}
    >
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/analysis" element={<TransactionAnalysisPage />} />
        <Route path="/transactions" element={<TransactionHistoryPage />} />
        <Route path="/alerts" element={<FraudAlertsPage />} />
        <Route path="/analytics" element={<RiskAnalyticsPage />} />
        <Route path="/inspector" element={<SecurityInspectorPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppLayout>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/*" element={<ProtectedShell />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
