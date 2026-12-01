# TrustPay — System Architecture & Design System

## 1. High-Level Application Architecture

TrustPay follows a modular four-tier architecture separating presentation, API orchestration, ML risk inference, and persistent storage:

```mermaid
flowchart LR
    UI["Frontend (React + TypeScript + Vite)"] -->|HTTPS / JSON| API["Backend API (FastAPI)"]
    API -->|Read / Write| DB[("Database (SQLite / PostgreSQL)")]
    API -->|Feature Vector| RISK["Hybrid Risk Engine"]
    RISK -->|Deterministic Checks| RULES["Rule Engine"]
    RISK -->|Score & Reason Codes| ML["ML Inference Service (scikit-learn)"]
    TRAIN["Offline ML Training Pipeline"] -->|Serialized Model + Metadata| ML
    DATA["Public / Synthetic Datasets"] --> TRAIN
```

---

## 2. Layer Responsibilities

### 2.1 Frontend (`frontend/`)
- **Technology:** React, TypeScript, Vite.
- **Responsibilities:**
  - Authentication views and session token handling.
  - Transaction Scoring Simulator (submit test transactions and inspect real-time risk score, decision, and reason codes).
  - Transaction Monitoring Queue (filterable, sortable, paginated tabular view with static status badges).
  - Case Review Detail View (inspect feature contributions, rule triggers, and submit analyst approve/block decisions).
  - Analytics & Model Health Dashboard (KPI cards, score distribution, decision breakdown).
- **Constraints:** Must strictly follow Section 4 (Design System & No-Glow / No-Animation Rule).

### 2.2 Backend API (`backend/`)
- **Technology:** Python 3.15, FastAPI, Pydantic v2, SQLAlchemy, Alembic.
- **Responsibilities:**
  - Input validation, schema enforcement, and structured error responses.
  - Authentication and Role-Based Access Control (RBAC: `analyst`, `admin`).
  - Orchestrating the **Hybrid Risk Engine** (combining deterministic business/velocity rules with ML probability scores).
  - Persisting transactions, risk assessments, analyst decisions, and immutable audit logs.
  - Exposing REST endpoints under `/api/v1/*` and health/readiness probes (`/health`).

### 2.3 Machine Learning & Risk Engine (`ml/`)
- **Technology:** Python (`scikit-learn`, `pandas`, `numpy`, `joblib`).
- **Responsibilities:**
  - **Offline Training (`ml/train.py`):** Data cleaning, deterministic train/validation/test splitting (time-aware where applicable), class-imbalance handling, model training, evaluation (PR-AUC, ROC-AUC, precision/recall at target thresholds), and artifact export (`model.joblib` + `model_metadata.json`).
  - **Feature Engineering (`ml/features.py`):** Shared feature transformation used identically in both training and online inference to prevent training-serving skew.
  - **Online Inference & Explainability:** Returns calibrated risk score (`0–100`), risk tier (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), recommended action (`APPROVE`, `REVIEW`, `BLOCK`), and top human-readable reason codes.

### 2.4 Database (`backend/app/db/` & Migrations)
- **Technology:** SQLite (local development) / PostgreSQL (production).
- **Core Tables:**
  - `users`: User accounts, hashed passwords, roles, active status.
  - `merchants`: Merchant profiles, category codes (MCC), baseline risk tier.
  - `transactions`: Canonical payment events (amount, currency, channel, timestamp, card/account token, geo/device metadata).
  - `risk_assessments`: Model version, ML score, rule hits, composite score, decision, reason codes (JSON).
  - `review_decisions`: Analyst ID, previous/new decision, rationale, timestamp.
  - `audit_logs`: Append-only record of security and state-changing actions.

---

## 3. Proposed Repository Layout

```text
TrustPay/
├── PROJECT_PLAN.md
├── PROGRESS.md
├── ARCHITECTURE.md
├── DATASET_SOURCES.md
├── README.md
├── .gitignore
├── .env.example
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers
│   │   ├── core/           # Config, security, logging
│   │   ├── db/             # Session, base, migrations
│   │   ├── models/         # ORM models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Risk engine, review, analytics
│   ├── tests/
│   └── requirements.txt
├── ml/
│   ├── artifacts/          # Saved model binaries & metadata (gitignored if large)
│   ├── features.py         # Shared feature pipeline
│   ├── train.py            # Offline training & evaluation
│   ├── evaluate.py         # Metrics & threshold reporting
│   └── synthetic.py        # Deterministic synthetic data generator
├── data/
│   └── .gitkeep            # Local datasets (raw files gitignored)
└── frontend/
    ├── src/
    │   ├── components/
    │   ├── pages/
    │   ├── services/
    │   ├── styles/         # Global tokens enforcing no-glow/no-animation
    │   └── types/
    ├── package.json
    └── tsconfig.json
```

---

## 4. Design System & Strict No-Glow / No-Animation Rule

TrustPay's UI is designed as an **institutional, high-clarity financial risk console**. Every visual decision prioritizes legibility, density, and immediate state comprehension.

### 4.1 Strict No-Glow / No-Animation Rule (Mandatory)

1. **Zero Animations:**
   - **Forbidden:** CSS `@keyframes`, `animation` properties, `transition` properties, Framer Motion / GSAP / spring physics, animated loaders/spinners, skeleton shimmers, pulsing status dots, hover-lift transforms, and smooth-scroll effects.
   - **Required:** Instant, deterministic state changes. Loading states must use static text labels (e.g., `"Loading transactions..."`) or static progress indicators without motion.
2. **Zero Glows & Visual Flourishes:**
   - **Forbidden:** Colored or blurred `box-shadow` glows, `text-shadow` glows, neon accents, `backdrop-filter: blur(...)` glassmorphism, radial gradient auras, and decorative gradient borders.
   - **Required:** Crisp `1px solid` borders for separation and flat solid surface fills. Elevation, where needed for popovers/modals, may use only a subtle, neutral, non-glowing hairline border (`1px solid #CBD5E1`) without soft bloom.

### 4.2 Color Palette (Light Institutional Theme)

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F8FAFC` | Application background |
| `--bg-surface` | `#FFFFFF` | Cards, tables, panels |
| `--bg-subtle` | `#F1F5F9` | Table headers, secondary containers |
| `--border-default` | `#E2E8F0` | Primary 1px structural borders |
| `--border-strong` | `#CBD5E1` | Inputs, active/focused borders |
| `--text-primary` | `#0F172A` | Headings, primary values |
| `--text-secondary` | `#475569` | Labels, metadata |
| `--accent-primary` | `#1D4ED8` | Primary actions, active nav |
| `--status-low` | `#15803D` | Approved / Low risk (text/badge) |
| `--status-medium` | `#B45309` | Review / Medium risk |
| `--status-high` | `#B91C1C` | Blocked / High & Critical risk |

### 4.3 Typography & Layout Standards

- **Font Stack:** `Inter, system-ui, -apple-system, sans-serif` for UI; `JetBrains Mono, ui-monospace, monospace` for transaction IDs, scores, and timestamps.
- **Tabular Numerals:** All currency amounts, risk scores, percentages, and timestamps must use `font-variant-numeric: tabular-nums`.
- **Border Radius:** Clean, restrained radii (`4px` for badges/inputs, `6px` for cards/panels).
- **Focus Accessibility:** High-contrast `2px solid #1D4ED8` outline on keyboard focus (`:focus-visible`), rendered instantaneously without transition.
