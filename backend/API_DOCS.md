# TrustPay Backend API Documentation

**Base URL:** `/api/v1`  
**Authentication:** Bearer Token (`Authorization: Bearer <access_token>`) issued by `POST /api/v1/auth/login`.  
**Database:** MySQL 8.0+ (`backend/db/schema.sql` via `PyMySQL`) with SQLite local fallback.  
**Data Privacy:** Raw card numbers (`card_number`, `pan`), `cvv`/`cvc`, `pin`, `password`, and `ssn` are rejected with HTTP `400` and never stored.

---

## 1. System & Health

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Returns service liveness and UTC timestamp |
| `GET` | `/api/v1/status` | Public | Returns active phase, database dialect (`mysql`/`sqlite`), and module readiness |

---

## 2. Authentication

### `POST /api/v1/auth/login`
- **Body:** `{"username": "admin", "password": "..."}`
- **200 OK:** `{"access_token": "...", "token_type": "Bearer", "user": {"id": 1, "username": "admin", "email": "...", "role": "admin"}}`
- **401 Unauthorized:** Invalid credentials (logged as `LOGIN_FAILED` in `audit_logs`).

### `POST /api/v1/auth/logout` (Protected)
- Revokes the current token `jti` in `revoked_tokens` and logs `LOGOUT`.
- **200 OK:** `{"status": "logged_out"}`

### `GET /api/v1/auth/me` (Protected)
- Returns the authenticated user's profile (`id`, `username`, `email`, `role`).

---

## 3. Transaction Risk Prediction & History

### `POST /api/v1/transactions/predict` (Protected)
- **Body:** JSON object containing `Time`, `V1`–`V28`, `Amount`, and optional `merchant_name`, `channel`, `currency`, `transaction_ref`.
- **Validation:** Rejects missing/non-numeric/`NaN`/`Inf`/negative `Amount` or `Time`, and rejects any prohibited sensitive fields (`card_number`, `pan`, `cvv`, `pin`, `password`, `ssn`).
- **Behavior:** Scores via `ml/risk_engine.py`, persists to `transactions` + `prediction_history`, auto-creates an `OPEN` row in `fraud_alerts` if `risk_level` is `MEDIUM` or `HIGH`, and writes `TRANSACTION_SCORED` to `audit_logs`.
- **201 Created:** Returns `transaction_id`, `transaction_ref`, `prediction_id`, `alert_id`, `fraud_probability`, `fraud_probability_percent`, `risk_level`, `suggested_action`, `auto_decline_enabled: false`, and `limitations`.

### `GET /api/v1/transactions` (Protected)
- **Query Params:** `risk_level` (`LOW`|`MEDIUM`|`HIGH`), `search`, `limit` (`1..100`), `offset`.
- **200 OK:** `{"items": [...], "total": N, "limit": 25, "offset": 0}`

---

## 4. Dashboard Analytics

### `GET /api/v1/analytics/dashboard` (Protected)
- **200 OK:** Returns `total_transactions`, `total_volume_amount`, `average_fraud_probability_percent`, `risk_distribution` (`LOW`, `MEDIUM`, `HIGH`), `alerts` (`total_alerts`, `open_alerts_count`), and `model_info`.

---

## 5. Fraud Alerts & Review Workflow

### `GET /api/v1/alerts` (Protected)
- **Query Params:** `status` (`OPEN`|`IN_REVIEW`|`APPROVED`|`ESCALATED`|`DISMISSED`), `risk_level` (`MEDIUM`|`HIGH`).
- **200 OK:** `{"items": [...], "total": N}`

### `PATCH /api/v1/alerts/<alert_id>/review` (Protected)
- **Body:** `{"status": "APPROVED|ESCALATED|DISMISSED|IN_REVIEW", "review_notes": "..."}`
- Updates alert status, reviewer, timestamp, and logs `ALERT_REVIEWED` in `audit_logs`.

---

## 6. Report Export

### `GET /api/v1/reports/export` (Protected)
- **Query Params:** `format=csv` (default, `text/csv` attachment) or `format=json`.
- Logs `REPORT_EXPORTED` in `audit_logs`.

---

## 7. MySQL Setup

1. Create the schema in MySQL 8.0+:
   ```sql
   SOURCE backend/db/schema.sql;
   ```
2. Set `DATABASE_URL` in `.env`:
   ```ini
   DATABASE_URL=mysql+pymysql://trustpay_user:your_password@127.0.0.1:3306/trustpay
   ```
