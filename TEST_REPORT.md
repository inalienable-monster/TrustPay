# TrustPay — Phase 9 Testing, Security & Quality Assurance Report

**Date:** 2026-12-05  
**Result:** `20 / 20` automated backend & ML tests passing; frontend `tsc --noEmit` + `vite build` passing with 0 errors.

---

## 1. Automated Test Execution Results

### Backend, ML, Security & Leakage Suite (`pytest ml\tests backend\tests -v`)
**Result:** **`20 passed in 4.87s`** (0 failed, 0 skipped)

- **ML & Leakage Tests (`ml/tests/`):**
  - `test_zero_train_test_row_overlap_no_leakage`: Verified `0` overlapping rows between `train.npz` and `test.npz`.
  - `test_model_metadata_metrics_and_confusion_matrix_consistency`: Verified `TN+FP+FN+TP == 56,746` and `TP+FN == 95`.
  - `test_compute_classification_metrics_exactness`: Verified precision/recall/F1/confusion matrix math.
  - `test_smote_only_oversamples_minority`, `test_all_four_models_fit_predict_and_joblib_roundtrip`, `test_saved_production_artifacts_loadable`.
  - `test_stratified_split_preserves_ratio`, `test_preprocessor_fits_only_on_train_and_transforms_record`.
  - `test_all_three_risk_categories_from_real_data`, `test_configurable_thresholds`, `test_invalid_transaction_inputs_raise_validation_error`, `test_consistent_preprocessing_between_training_and_prediction`.
- **Backend & Security Tests (`backend/tests/`):**
  - `test_health_endpoint`, `test_status_endpoint`.
  - `test_auth_login_me_and_logout_revocation`, `test_prediction_alerts_analytics_and_export_flow`.
  - `test_password_is_hashed_and_never_stored_plaintext`: Confirmed Werkzeug hash format (`scrypt:` / `pbkdf2:`).
  - `test_sql_injection_attempts_blocked_by_parameterization`: Verified SQLi payloads in login & search cannot bypass auth or leak rows.
  - `test_all_protected_endpoints_reject_unauthenticated_requests`: Verified all 10 protected routes return `401` without a valid Bearer token.
  - `test_error_handlers_and_sensitive_data_not_logged`: Verified `404`/`405` JSON handlers, `cvv` rejection (`400`), and absence of `cvv`/passwords in `audit_logs`.

### Frontend Verification (`frontend/`)
- `npm.cmd run typecheck` (`tsc --noEmit`): **Passed (0 errors)**
- `npm.cmd run build` (`vite build`): **Passed (`1599` modules transformed, built in `3.02s`)**

---

## 2. Security & Hygiene Audit

- **Tracked Files (`git ls-files`):** Verified `.env`, `kaggle.json`, `.db`, `.joblib`, and `creditcard.csv` are NOT tracked in Git.
- **Sensitive Data Protection:** `card_number`, `pan`, `cvv`, `cvc`, `pin`, `password`, `ssn`, and `cardholder_name` are rejected with HTTP `400 sensitive_data_rejected` and never stored or logged.
- **Dead Code Removed:** Deleted unused `frontend/src/pages/DesignSystemPage.tsx` left over from Phase 1.

---

## 3. Resolved Issues Across Phases

1. **Windows ARM64 Application Control on Native Binaries:** Configured `@rollup/wasm-node` and `esbuild-wasm` overrides for Vite, and built pure-NumPy ML + `PyMySQL`/`sqlite3` DB layers so zero blocked `.pyd`/`.node` extensions are required at runtime.
2. **Pickle Module Path (`__main__`):** Re-saved `ml/artifacts/preprocessor.joblib` under `ml.preprocess` so Flask loads it cleanly across processes.
3. **Flask Reloader `sys.path`:** Added `REPO_ROOT` to `sys.path` in `backend/run.py` and `backend/app/api/analytics.py`.

---

## 4. Remaining Limitations

1. **MySQL Runtime:** MySQL Server is not installed/running on `127.0.0.1:3306` on this host, so live DB tests executed against the SQLite fallback (`trustpay.db`). Running against MySQL requires starting MySQL 8.0+, sourcing `backend/db/schema.sql`, and setting `DATABASE_URL` in `.env`.
2. **Headless Browser Screenshots:** Chrome remote debugging (`DevToolsActivePort`) was not enabled on this host, so browser-level visual inspection was not automated via `chrome_devtools`; UI build, routing, and live Vite-to-Flask API integration were verified via `tsc`, `vite build`, and live HTTP calls.
3. **Dataset Domain Scope:** Model features (`V1`–`V28`) come from the historical PCA-anonymized ULB dataset; live production deployment would require retraining on domain-native payment features and recalibrating provisional risk thresholds (`0-30%`, `>30-70%`, `>70%`).
