# TrustPay — Project Plan & Live Phase Checklist

**Tracking Rule:** `[ ]` = pending, `[x]` = implemented and verified via execution/tests.

---

## PHASE 0 — REPOSITORY AUDIT AND PLANNING
- [x] Workspace and Git status inspected (`c:\Users\HP\Desktop\TrustPay`)
- [x] Architecture and layer responsibilities defined (`ARCHITECTURE.md`)
- [x] Design system and strict No-Glow / No-Animation rule documented (`ARCHITECTURE.md`)
- [x] Dataset sources and canonical schema documented (`DATASET_SOURCES.md`)

## PHASE 1 — PROJECT SETUP AND DESIGN FOUNDATION
- [x] React + Vite + TypeScript configured (`frontend/`)
- [x] Tailwind CSS configured (`frontend/tailwind.config.js`)
- [x] Flask backend configured (`backend/app/__init__.py`)
- [x] Python `.venv` and dependencies installed (`backend/requirements.txt`, `frontend/package.json`)
- [x] Global design tokens, typography, and layout foundation verified (`npm.cmd run build`, `pytest`)

## PHASE 2 — DATASET ACQUISITION AND VALIDATION
- [x] KaggleHub configured and `mlg-ulb/creditcardfraud` downloaded (`ml/download_datasets.py`)
- [x] `data/raw/creditcard.csv` extracted and gitignored (`284,807` rows × `31` columns)
- [x] Dataset schema, class counts (`284,315` genuine / `492` fraud), missing values (`0`), and duplicates (`1,081`) validated (`ml/validate_datasets.py`)

## PHASE 3 — DATA PREPROCESSING AND EDA
- [x] EDA statistics, report, and 5 PNG charts generated (`ml/eda.py`, `data/reports/eda/`)
- [x] Exact duplicate rows (`1,081`) removed prior to splitting (`283,726` unique rows)
- [x] Stratified 80/20 split created without SMOTE (`226,980` train / `56,746` test)
- [x] `RobustScaler` fit on `X_train` only and saved (`ml/preprocess.py`, `ml/artifacts/preprocessor.joblib`, `test_preprocess.py`)

## PHASE 4 — MACHINE LEARNING MODEL DEVELOPMENT
- [x] Logistic Regression, Decision Tree, Random Forest, and XGBoost trained with 3-fold Stratified CV + GridSearch (`ml/train.py`)
- [x] SMOTE (`sampling_ratio=0.1`) applied strictly inside training folds
- [x] Thresholds tuned on OOF CV and evaluated on untouched test set (`Random Forest` selected: `PR-AUC=0.8842`, `F1=0.8639`)
- [x] Best model, metadata, comparison report, and 4 evaluation charts saved (`ml/artifacts/fraud_model.joblib`, `test_models.py`)

## PHASE 5 — TRUSTPAY RISK SCORING ENGINE
- [x] Reusable `RiskScoringEngine` implemented with strict input validation (`ml/risk_engine.py`)
- [x] Configurable Low (`0–30%`), Medium (`>30–70%`), High (`>70%`) thresholds and decision-support actions implemented
- [x] Probability calibration evaluated on test set (`Brier=0.001079`, `ECE=0.01348`, `05_calibration_curve.png`)
- [x] All 3 risk bands, invalid inputs, and preprocessing consistency tested (`test_risk_engine.py`)

## PHASE 6 — BACKEND AND DATABASE DEVELOPMENT
- [x] MySQL 8.0+ DDL schema created (`backend/db/schema.sql`)
- [ ] Live MySQL Server connection verified *(Blocked: MySQL Server not running on `127.0.0.1:3306`; SQLite fallback active)*
- [x] Auth (`login`, `logout`, `me`), password hashing, and token revocation implemented (`auth_service.py`)
- [x] Prediction, history, dashboard analytics, alerts, alert review, and CSV/JSON export APIs tested (`test_api_endpoints.py`)
- [x] API documentation created (`backend/API_DOCS.md`)

## PHASE 7 — TRUSTPAY FRONTEND DEVELOPMENT
- [x] Global responsive layout, `Manrope` + `Inter` typography, and strict No-Glow / No-Animation CSS implemented
- [x] All 7 pages built and connected to Flask APIs (`Login`, `Dashboard`, `Transaction Analysis`, `Transaction History`, `Fraud Alerts`, `Risk Analytics`, `Settings`)
- [x] Frontend TypeScript check and Vite production build verified (`tsc --noEmit`, `vite build`)

## PHASE 8 — FULL-STACK INTEGRATION
- [x] End-to-end Vite-to-Flask-to-ML-to-DB flow verified with real ULB transactions
- [x] Post-restart database persistence verified (`trustpay.db`)

## PHASE 9 — TESTING, SECURITY AND QUALITY ASSURANCE
- [x] Security, SQL injection, password hashing, and ML leakage tests passed (`20 passed in 4.39s`)
- [x] Unused dead code removed (`DesignSystemPage.tsx`) and `TEST_REPORT.md` generated
- [ ] Automated headless Chrome UI screenshots captured *(Blocked: Chrome `DevToolsActivePort` remote debugging not enabled on host)*

## PHASE 10 — DOCUMENTATION AND DEPLOYMENT READINESS
- [x] Complete `README.md`, `docs/DEMO_GUIDE.md`, `docs/DEPLOYMENT.md`, and `backend/wsgi.py` created
- [x] Secrets hygiene (`git ls-files`) and local production build (`vite build`) verified
- [ ] Push Phase 10 documentation to GitHub *(Pending explicit user permission)*
- [ ] Production deployment *(Pending explicit user permission)*
