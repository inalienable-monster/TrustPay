# TrustPay — Payment Risk & Fraud Decision Console

## 1. Project Introduction

TrustPay is a full-stack payment fraud-detection and risk-scoring platform built as a decision-support console for financial risk analysts and administrators. It combines a React + TypeScript + Tailwind CSS frontend, a Flask REST API, a pure-NumPy machine learning pipeline trained on real credit card transaction data, and a MySQL-compatible relational persistence layer (with automatic SQLite fallback for zero-config local execution).

> **Decision-Support Guardrail:** TrustPay treats all ML predictions as decision-support signals (`auto_decline_enabled: false`) and never automatically declines real financial transactions.

---

## 2. Problem Statement

Electronic payment systems face severe class imbalance in fraud detection: fraudulent transactions typically represent less than `0.2%` of total payment volume. Naive accuracy-optimizing classifiers fail in this regime, while poorly calibrated or opaque models either flood analysts with false positives or miss high-risk fraud. Furthermore, real-world payment systems must enforce strict privacy boundaries (never storing raw card numbers, CVVs, or passwords) and maintain auditable human-in-the-loop review workflows.

---

## 3. Objectives

1. Acquire, validate, and analyze a real-world imbalanced payment fraud dataset without data leakage.
2. Train and compare four ML model families (Logistic Regression, Decision Tree, Random Forest, and XGBoost) using Stratified Cross-Validation and fold-isolated SMOTE.
3. Wrap the selected model in a reusable `RiskScoringEngine` with calibrated probability evaluation, configurable risk bands (`LOW`, `MEDIUM`, `HIGH`), input validation, and explicit model limitations.
4. Build a secure Flask backend with hashed passwords, revocable Bearer tokens, parameterized SQL queries, audit logging, and a MySQL schema (`backend/db/schema.sql`).
5. Deliver a clean, institutional React console enforcing a strict **No-Glow / No-Animation** design system, connected end-to-end to real backend APIs.

---

## 4. System Architecture

```mermaid
flowchart LR
    UI["Frontend (React + TypeScript + Vite + Tailwind)"] -->|HTTPS / REST JSON| API["Flask API (backend/app)"]
    API -->|Bearer Auth & Audit| AUTH["Auth & Audit Services"]
    API -->|Parameterized SQL| DB[("MySQL 8.0+ / SQLite Fallback")]
    API -->|Validated Features| RISK["RiskScoringEngine (ml/risk_engine.py)"]
    RISK -->|RobustScaler| PREP["TrustPayPreprocessor"]
    RISK -->|predict_proba| MODEL["Random Forest (fraud_model.joblib)"]
    TRAIN["ml/train.py (3-Fold CV + Fold-Only SMOTE)"] -->|Artifacts + Metadata| MODEL
    DATA["ULB creditcard.csv (data/raw)"] --> TRAIN
```

---

## 5. Technology Stack

- **Frontend:** React `18.3`, TypeScript `5.6`, Vite `6.4` (`@rollup/wasm-node` + `esbuild-wasm`), Tailwind CSS `3.4`, React Router `6.28`, Lucide React.
- **Typography & Design System:** `Manrope` (headings), `Inter` (body), `JetBrains Mono` (tabular IDs/scores), strict No-Glow / No-Animation institutional light theme.
- **Backend:** Python `3.15`, Flask `3.1`, Flask-CORS `5.0`, `itsdangerous` signed tokens, Werkzeug password hashing, `PyMySQL` (`1.2.4`) + `sqlite3`.
- **Machine Learning & Visualization:** `numpy` (`2.5.5`), `joblib` (`1.6.0`), `matplotlib` (`3.11.2`), `kagglehub` (`1.0.3`).
- **Testing:** `pytest` (`8.3.4`), TypeScript `tsc --noEmit`.

---

## 6. Dataset Sources & Descriptions

- **Primary Dataset:** [ULB Credit Card Fraud Detection (`mlg-ulb/creditcardfraud`)](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)
- **Attribution & License:** Machine Learning Group — Université Libre de Bruxelles (ULB) & Worldline; Database Contents License (DbCL) v1.0.
- **Dimensions:** `284,807` transactions × `31` columns (`Time`, `V1`–`V28` PCA-anonymized features, `Amount`, `Class`).
- **Class Distribution:** `284,315` genuine (`99.8273%`) and `492` fraud (`0.1727%`).
- **Data Quality:** `0` missing values; `1,081` exact duplicate rows identified and removed prior to train-test splitting.
- **Documentation:** See [DATASET_SOURCES.md](DATASET_SOURCES.md) and `ml/validate_datasets.py`.

---

## 7. Preprocessing Methodology

Implemented in [ml/preprocess.py](ml/preprocess.py) (`TrustPayPreprocessor`):
1. **Deduplication Before Splitting:** Removed `1,081` exact duplicate rows (`283,726` unique rows remaining) so identical records cannot leak across splits.
2. **Stratified Train-Test Split (`80/20`, `random_state=42`):**
   - Train split: `226,980` rows (`226,602` genuine, `378` fraud, `0.1665%`).
   - Test split (untouched): `56,746` rows (`56,651` genuine, `95` fraud, `0.1674%`).
3. **Leakage-Free Scaling:** `RobustScaler` (median & IQR) fit **strictly on `X_train`** for `Time` (`median=84723.5`, `IQR=85125.25`) and `Amount` (`median=22.0`, `IQR=72.1`), then saved to `ml/artifacts/preprocessor.joblib` and `ml/artifacts/preprocessing_config.json` for backend reuse.
4. **Imbalance Handling:** SMOTE (`sampling_ratio=0.1`) is applied **only inside training folds** during 3-fold Stratified CV and on `X_train` during final fitting—never on validation folds or `X_test`.

---

## 8. ML Algorithm Descriptions

Implemented in [ml/models_core.py](ml/models_core.py) and [ml/train.py](ml/train.py):
1. **Logistic Regression (`NumpyLogisticRegression`):** L2-regularized binary cross-entropy classifier trained with mini-batch Adam optimization.
2. **Decision Tree (`NumpyDecisionTreeClassifier`):** CART binary tree using Gini impurity and quantile split candidates.
3. **Random Forest (`NumpyRandomForestClassifier`):** Bagged ensemble of `NumpyDecisionTreeClassifier` estimators with `sqrt(n_features)` feature subsampling.
4. **XGBoost (`NumpyXGBoostClassifier`):** Second-order gradient-boosted decision trees using exact gradient/hessian leaf weights and L2 leaf regularization (`reg_lambda`).

---

## 9. Evaluation Metrics

Because accuracy is misleading on `0.17%` fraud prevalence, models are evaluated using:
- **Precision-Recall AUC (PR-AUC)** (primary selection metric)
- **F1-Score**, **Precision**, **Recall**, and **Confusion Matrix** (`TN, FP, FN, TP`) at CV-tuned probability thresholds
- **ROC-AUC**
- **Probability Calibration:** Brier Score and Expected Calibration Error (ECE, 10 bins) via [ml/evaluate_calibration.py](ml/evaluate_calibration.py).

---

## 10. Actual Experimental Results

Evaluated on the untouched held-out test set (`56,746` rows, `95` fraud):

| Model | Tuned Threshold | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | TP | FP | FN |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Random Forest (Selected)** | `0.80` | **0.9865** | `0.7684` | **0.8639** | **0.8842** | `0.9803` | `73` | `1` | `22` |
| **XGBoost** | `0.83` | `0.8587` | **0.8316** | `0.8449` | `0.8774` | `0.9883` | `79` | `13` | `16` |
| **Logistic Regression** | `0.95` | `0.7879` | `0.8211` | `0.8041` | `0.7722` | **0.9889** | `78` | `21` | `17` |
| **Decision Tree** | `0.92` | `0.8000` | `0.8000` | `0.8000` | `0.7078` | `0.9611` | `76` | `19` | `19` |

- **Calibration (`Random Forest`):** `Brier Score = 0.001079`, `ECE = 0.01348`.
- **Provisional Risk Band Performance (`test.npz`):**
  - `LOW (0–30%)`: `56,620` transactions, `10` fraud (`0.0177%` observed rate)
  - `MEDIUM (>30–70%)`: `41` transactions, `7` fraud (`17.0732%` observed rate)
  - `HIGH (>70%)`: `85` transactions, `78` fraud (`91.7647%` observed rate)

---

## 11. Database Schema

Defined in [backend/db/schema.sql](backend/db/schema.sql) (MySQL 8.0+) and [backend/app/db/database.py](backend/app/db/database.py):
- `admin_users`: Hashed credentials (`werkzeug.security`), roles, active flag, `last_login_at`.
- `revoked_tokens`: Revoked token `jti` entries for logout invalidation.
- `transactions`: Non-sensitive transaction metadata (`transaction_ref`, `time_seconds`, `amount`, `currency`, `channel`, `merchant_name`, sanitized `features_json`). Raw PAN/CVV/PINs are rejected and never stored.
- `prediction_history`: Persistent ML probability, risk level, suggested action, and limitations.
- `fraud_alerts`: Auto-created `OPEN` alerts for `MEDIUM`/`HIGH` predictions with analyst review status (`IN_REVIEW`, `APPROVED`, `ESCALATED`, `DISMISSED`).
- `audit_logs`: Append-only security & operational event log.

---

## 12. API Documentation

Full endpoint specifications are in [backend/API_DOCS.md](backend/API_DOCS.md). Summary:
- `GET /api/v1/health`, `GET /api/v1/status`
- `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- `POST /api/v1/transactions/predict`, `GET /api/v1/transactions`, `GET /api/v1/transactions/<id>`
- `GET /api/v1/analytics/dashboard`, `GET /api/v1/analytics/models`
- `GET /api/v1/alerts`, `PATCH /api/v1/alerts/<id>/review`
- `GET /api/v1/reports/export?format=csv|json`

---

## 13. Installation Instructions

```powershell
# 1. Create & activate Python virtual environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r ml\requirements.txt

# 2. Configure environment variables
copy .env.example .env

# 3. Install frontend dependencies
cd frontend
npm install
cd ..
```

---

## 14. Execution Instructions

```powershell
# Terminal 1 — Start Flask Backend (http://127.0.0.1:5000)
.\.venv\Scripts\python.exe backend\run.py

# Terminal 2 — Start React + Vite Frontend (http://127.0.0.1:5173)
cd frontend
npm run dev
```

Default local development login: `admin` (or `admin@trustpay.local`) / `TrustPayAdmin#2026`.  
Run automated verification:
```powershell
.\.venv\Scripts\python.exe -m pytest ml\tests backend\tests -v
cd frontend; npm run typecheck; npm run build
```

---

## 15. Troubleshooting Guide

- **PowerShell `npm.ps1` Execution Policy Error:** Run `npm.cmd` instead of `npm` (e.g., `npm.cmd run dev`, `npm.cmd run build`).
- **Windows ARM64 Application Control (`ERR_DLOPEN_FAILED` on Rollup/esbuild):** `frontend/package.json` includes `overrides` for `@rollup/wasm-node` and `esbuild-wasm`. If `node_modules` was installed without them, delete `frontend/node_modules` and `package-lock.json` and run `npm.cmd install`.
- **MySQL Not Running Locally:** If port `3306` is unavailable, keep `DATABASE_URL=sqlite:///trustpay.db` in `.env` for local execution; switch to `mysql+pymysql://...` once MySQL 8.0+ is running and `backend/db/schema.sql` is sourced.

---

## 16. Project Limitations

1. **Historical PCA Features:** The ULB dataset provides anonymized `V1`–`V28` PCA components rather than raw merchant/device/IP velocity signals.
2. **Provisional Risk Bands:** The `0–30%`, `>30–70%`, `>70%` bands are baseline cutoffs that require calibration against live production chargeback rates.
3. **Local Database Fallback:** Local development on this host uses SQLite (`trustpay.db`) because MySQL Server is not running on port `3306`.

---

## 17. Future Scope

- Retrain on domain-native payment features (merchant category, velocity windows, device fingerprint, geo-distance).
- Add scheduled model drift monitoring and automated threshold recalibration.
- Add role-based multi-analyst assignment queues and webhook/SIEM alerting.

---

## 18. References

1. Dal Pozzolo, A., Caelen, O., Johnson, R. A., & Bontempi, G. (2015). *Calibrating Probability with Undersampling for Unbalanced Classification*. IEEE SSCI.
2. Chawla, N. V., Bowyer, K. W., Hall, L. O., & Kegelmeyer, W. P. (2002). *SMOTE: Synthetic Minority Over-sampling Technique*. JAIR, 16, 321–357.
3. Chen, T., & Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System*. ACM SIGKDD.
4. ULB Credit Card Fraud Detection Dataset: https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud
