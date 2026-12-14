# TrustPay — Academic Demonstration Guide

## 1. Live Demonstration Flow

1. **Open Application:** Navigate to `http://127.0.0.1:5173/login`.
2. **Sign In:** Log in with `admin` / `TrustPayAdmin#2026` (verify invalid password shows error banner).
3. **Dashboard (`/`):** Show live KPIs (Total Transactions, Genuine, Fraud Signals, High-Risk), Risk Category Distribution, Daily Volume, and Date Filter.
4. **Transaction Analysis (`/analysis`):**
   - Click **Low-Risk Preset** → Submit → Observe `LOW RISK` (`0.5%` probability, `APPROVE_STANDARD_MONITORING`, `auto_decline_enabled: false`).
   - Click **High-Risk Preset** → Submit → Observe `HIGH RISK` (`95.2%` probability, `ESCALATE_MANUAL_REVIEW`, auto-created alert, and explicit `Model Output Limitations`).
5. **Transaction History (`/transactions`):** Search/filter by `HIGH`, click **Inspect** to show sanitized PCA feature vector, and click **Export CSV**.
6. **Fraud Alerts (`/alerts`):** Filter by `OPEN`, click **Review**, set status to `ESCALATED` with analyst notes, and click **Mark as Reviewed**.
7. **Risk Analytics (`/analytics`):** Present the 4-model comparison table (`Random Forest` selected: `PR-AUC=0.8842`, `F1=0.8639`, `ROC-AUC=0.9803`), Confusion Matrix (`TN=56,650`, `FP=1`, `FN=22`, `TP=73`), and Calibration (`ECE=0.01348`, `Brier=0.001079`).
8. **Settings (`/settings`):** Show admin profile, live database dialect, and **Sign Out & Revoke Session**.

---

## 2. Verified Example Transactions (Observed Outputs)

| Example | Merchant | Amount | Fraud Prob. | Risk Level | Suggested Action |
| :--- | :--- | ---: | ---: | :--- | :--- |
| **Low Risk** | `E2E Safe Merchant` | `$149.62` | `0.50%` | `LOW` | `APPROVE_STANDARD_MONITORING` |
| **Medium Risk** | ULB Sample (`Class=0`) | `$2.00` | `59.52%` | `MEDIUM` | `QUEUE_FOR_ANALYST_REVIEW` |
| **High Risk** | `E2E HighRisk Merchant` | `$0.00` | `95.20%` | `HIGH` | `ESCALATE_MANUAL_REVIEW` |

---

## 3. Report Charts & Visual Assets

- **EDA Charts (`data/reports/eda/`):** `01_class_distribution.png`, `02_amount_distribution.png`, `03_time_distribution.png`, `04_top_features_comparison.png`, `05_correlation_heatmap.png`.
- **Model & Calibration Charts (`data/reports/models/`):** `01_confusion_matrices.png`, `02_roc_curves.png`, `03_pr_curves.png`, `04_model_comparison.png`, `05_calibration_curve.png`.
- *Note on UI Screenshots:* Automated `chrome_devtools` screenshots were not captured because Chrome remote debugging (`DevToolsActivePort`) was not enabled on this host; live UI screens can be demonstrated directly at `http://127.0.0.1:5173`.
