# TrustPay — Project Plan

## 1. Executive Summary

TrustPay is a greenfield payment risk, fraud-detection, and trust-scoring platform. A Phase 0 audit of `c:\Users\HP\Desktop\TrustPay` confirmed that the workspace is currently empty (0 files, 0 subdirectories, no `.git` repository). This plan defines the target architecture, tooling prerequisites, and phase-wise development checklist from repository initialization through verified end-to-end delivery.

---

## 2. Repository & Environment Baseline (Observed in Phase 0)

| Item | Observed State | Action Required in Phase 1 |
| :--- | :--- | :--- |
| Workspace files | Empty (`0` files, `0` directories) | Scaffold directory structure |
| Git repository | Not initialized (`no .git`) | Run `git init` and add `.gitignore` |
| Python runtime | Python `3.15.2`, pip `26.2.2` | Create isolated `.venv` |
| Node.js / npm | Not found in `PATH` | Install Node.js LTS (for frontend build) |

---

## 3. Target Technology Stack

- **Frontend:** React + TypeScript + Vite (strictly adhering to the No-Glow / No-Animation design system in `ARCHITECTURE.md`).
- **Backend API:** Python + FastAPI + Pydantic v2 + SQLAlchemy (or SQLModel) + Uvicorn.
- **ML & Risk Engine:** Python (`scikit-learn`, `pandas`, `numpy`, `joblib`) with deterministic rule-engine fallback and reason-code generation.
- **Database:** SQLite for zero-config local development; PostgreSQL-compatible schema and migrations (Alembic) for production readiness.
- **Testing & Quality:** `pytest` + `httpx` (backend/ML), `vitest` / TypeScript `tsc --noEmit` (frontend), `ruff` (Python linting).

---

## 4. Phase-Wise Development Checklist

### Phase 0 — Repository Audit and Project Planning (Current)
- [x] Inspect all existing files and directories.
- [x] Inspect `README.md` and existing documentation (none present).
- [x] Inspect Git branch and working-tree status (uninitialized).
- [x] Identify existing technologies, dependencies, reusable components, and gaps.
- [x] Define final application architecture and layer responsibilities.
- [x] Document the design system and strict no-glow/no-animation rule.
- [x] Create `PROJECT_PLAN.md`, `PROGRESS.md`, `ARCHITECTURE.md`, and `DATASET_SOURCES.md`.
- [ ] Obtain user approval on the Phase 0 audit report and plan.

### Phase 1 — Repository & Environment Scaffolding
- [ ] Initialize Git repository (`git init`) with `.gitignore` and `README.md`.
- [ ] Create monorepo folder structure (`backend/`, `frontend/`, `ml/`, `data/`, `docs/`).
- [ ] Set up Python virtual environment (`.venv`) and `backend/requirements.txt` / `pyproject.toml`.
- [ ] Verify/install Node.js LTS and scaffold `frontend/` with React + TypeScript + Vite.
- [ ] Configure environment variable templates (`.env.example`) without committing secrets.

### Phase 2 — Database Schema & Core Backend Foundation
- [ ] Define relational models: `users`, `merchants`, `transactions`, `risk_assessments`, `review_decisions`, `audit_logs`.
- [ ] Set up Alembic migrations and local SQLite initialization script.
- [ ] Implement FastAPI application skeleton, health endpoint (`/health`), structured logging, and CORS/security headers.
- [ ] Implement authentication & role-based access control (analyst, admin).

### Phase 3 — Dataset Ingestion & ML Pipeline
- [ ] Implement dataset download/preparation scripts per `DATASET_SOURCES.md` (with synthetic fallback generator).
- [ ] Build canonical feature engineering pipeline (velocity, amount ratios, device/geo/time signals).
- [ ] Train baseline fraud/trust scoring model, evaluate PR-AUC / ROC-AUC / F1, and serialize model artifact + metadata.
- [ ] Implement explainability / reason-code mapper for each prediction.

### Phase 4 — Risk Scoring Service & Backend APIs
- [ ] Integrate ML inference + deterministic rule engine into a unified `RiskScoringService`.
- [ ] Implement transaction submission & real-time scoring endpoint (`POST /api/v1/transactions/score`).
- [ ] Implement transaction history, filtering, and detail endpoints (`GET /api/v1/transactions`).
- [ ] Implement analyst review workflow endpoints (approve / flag / block + audit log).
- [ ] Implement metrics & dashboard summary endpoints (`GET /api/v1/analytics/summary`).

### Phase 5 — Frontend Application & Design System Implementation
- [ ] Implement global CSS tokens enforcing the strict **No-Glow / No-Animation** rule.
- [ ] Build core layout shell (static sidebar navigation, top header, tabular data views).
- [ ] Build Live Transaction Simulator / Scorer form with instant risk breakdown & reason codes.
- [ ] Build Transaction Queue & Analyst Case Review detail drawer/view.
- [ ] Build Risk Analytics & Model Health overview (static charts/tables, zero animations).

### Phase 6 — Testing, Verification & Hardening
- [ ] Write unit and integration tests for backend endpoints, rule engine, and ML inference.
- [ ] Run frontend type-checking, build verification, and UI compliance check (verify zero animations/glows).
- [ ] Run end-to-end smoke test across Frontend -> Backend -> ML -> Database.
- [ ] Update `README.md` and `PROGRESS.md` with verified run instructions and test results.
