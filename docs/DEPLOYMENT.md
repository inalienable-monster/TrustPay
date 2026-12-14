# TrustPay — Production Deployment Readiness Guide

> **Note:** Do not deploy or push without explicit authorization. This guide documents the verified production configuration and hosting requirements.

---

## 1. Hosting Requirements

- **Compute:** 2+ vCPU, 2+ GB RAM (Python 3.11+ runtime for Flask + `numpy` inference).
- **Database:** MySQL 8.0+ (InnoDB, `utf8mb4_unicode_ci`).
- **Reverse Proxy:** Nginx or Caddy terminating TLS (HTTPS) and serving `frontend/dist/` static assets while proxying `/api/*` to the WSGI backend.

---

## 2. Production Environment Configuration

Copy `.env.example` to `.env` on the target server and set:

```ini
FLASK_ENV=production
FLASK_DEBUG=0
SECRET_KEY=<generate-64-char-cryptographic-random-secret>
TOKEN_EXPIRATION_SECONDS=28800
CORS_ORIGINS=https://trustpay.yourdomain.com
DATABASE_URL=mysql+pymysql://trustpay_user:<strong-password>@<mysql-host>:3306/trustpay
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_EMAIL=admin@yourdomain.com
DEFAULT_ADMIN_PASSWORD=<strong-initial-password>
```

---

## 3. Database & Application Build Steps

1. **Initialize MySQL Schema:**
   ```sql
   SOURCE backend/db/schema.sql;
   ```
2. **Build Frontend Static Bundle:**
   ```powershell
   cd frontend
   npm run build
   ```
   Output is generated in `frontend/dist/`.
3. **Run Backend via WSGI (`backend/wsgi.py`):**
   - Linux: `gunicorn -w 4 -b 127.0.0.1:5000 backend.wsgi:application`
   - Windows: `waitress-serve --host=127.0.0.1 --port=5000 backend.wsgi:application`
