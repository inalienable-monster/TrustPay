# TrustPay — Payment Risk & Fraud Decision Console

TrustPay is a full-stack payment fraud-detection and risk-scoring platform combining a React + TypeScript + Tailwind CSS console, a Flask REST API, a pure-NumPy ML pipeline trained on the ULB Credit Card Fraud dataset, and a MySQL-compatible persistence layer (with SQLite local fallback).

> **Decision-Support Guardrail:** TrustPay treats all ML predictions as decision-support signals (`auto_decline_enabled: false`) and never automatically declines real financial transactions.

---

## Architecture

- **Frontend (`frontend/`):** React 18, TypeScript, Vite, Tailwind CSS (`Manrope` + `Inter` + `JetBrains Mono`, strict No-Glow / No-Animation UI).
- **Backend (`backend/`):** Flask 3.1, `PyMySQL` + `sqlite3` dual-driver DB layer, `itsdangerous` signed Bearer tokens with `revoked_tokens` logout, Werkzeug password hashing, and `audit_logs`.
- **ML & Risk Engine (`ml/`):** Pure-NumPy Logistic Regression, Decision Tree, Random Forest (selected: `PR-AUC=0.8842`, `F1=0.8639`), and XGBoost; fold-isolated SMOTE; `RobustScaler` (`TrustPayPreprocessor`); and `RiskScoringEngine` with configurable `LOW` (`0-30%`), `MEDIUM` (`>30-70%`), and `HIGH` (`>70%`) bands.
- **Database (`backend/db/schema.sql`):** `admin_users`, `revoked_tokens`, `transactions`, `prediction_history`, `fraud_alerts`, `audit_logs`.

---

## Quick Start (Local Development)

### 1. Python Environment & Backend
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r ml\requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe backend\run.py
```
Backend runs at `http://127.0.0.1:5000` (`/api/v1/health`).

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at `http://127.0.0.1:5173` (default local dev login: `admin` / `TrustPayAdmin#2026` — override via `.env` in production).

### 3. Dataset & ML Pipeline (Optional Re-Run)
```powershell
.\.venv\Scripts\python.exe ml\download_datasets.py
.\.venv\Scripts\python.exe ml\validate_datasets.py
.\.venv\Scripts\python.exe ml\eda.py
.\.venv\Scripts\python.exe ml\preprocess.py
.\.venv\Scripts\python.exe ml\train.py
.\.venv\Scripts\python.exe ml\evaluate_calibration.py
```

---

## Running Tests

```powershell
# Backend, ML, Security & Leakage QA tests
.\.venv\Scripts\python.exe -m pytest ml\tests backend\tests -v

# Frontend TypeScript check & production build
cd frontend
npm run typecheck
npm run build
```
