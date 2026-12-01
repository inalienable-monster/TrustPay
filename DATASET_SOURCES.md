# TrustPay — Dataset Sources & Validation Setup

## 1. Primary Dataset (Acquired & Validated)

- **Name:** ULB Credit Card Fraud Detection
- **Kaggle Handle:** `mlg-ulb/creditcardfraud`
- **Source URL:** https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud
- **Authors / Attribution:** Machine Learning Group — Université Libre de Bruxelles (ULB) & Worldline
- **License:** Database Contents License (DbCL) v1.0
- **Local Storage Path (gitignored):** `data/raw/creditcard.csv` (`150,828,752` bytes)

### Validated Schema & Statistics
- **Dimensions:** `284,807` rows × `31` columns
- **Columns:** `Time`, `V1`–`V28`, `Amount`, `Class`
- **Class Counts:**
  - Genuine (`Class = 0`): `284,315`
  - Fraud (`Class = 1`): `492` (`0.1727%`)
- **Missing Values:** `0`
- **Duplicate Rows:** `1,081`
- **Amount Summary:** Min `0.0`, Median `22.0`, Mean `88.3496`, Max `25691.16`
- **Validation Reports:** `data/reports/creditcard_validation_report.json` and `data/reports/creditcard_validation_report.md`

---

## 2. Optional Dataset (Not Downloaded)

- **Name:** PaySim Mobile Money Simulator
- **Kaggle Handle:** `ealaxi/paysim1`
- **Source URL:** https://www.kaggle.com/datasets/ealaxi/paysim1
- **Status:** Optional; not downloaded in Phase 2. Note that PaySim has an incompatible schema (`step`, `type`, `amount`, `nameOrig`, `oldbalanceOrg`, etc.) and must **never** be merged with `creditcard.csv`.

---

## 3. Reproducible Acquisition & Validation Scripts

1. **Install dependencies:**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r ml\requirements.txt
   ```
2. **Download primary dataset:**
   ```powershell
   .\.venv\Scripts\python.exe ml\download_datasets.py
   ```
   *(Pass `--include-paysim` only if you explicitly want to download the optional PaySim dataset separately.)*
3. **Validate dataset & generate report:**
   ```powershell
   .\.venv\Scripts\python.exe ml\validate_datasets.py
   ```

---

## 4. Credentials & Repository Hygiene

- **No Credentials in Repo:** Never commit `kaggle.json`, API keys, or tokens. If Kaggle authentication is required in another environment, configure `~/.kaggle/kaggle.json` or set `KAGGLE_USERNAME` / `KAGGLE_KEY` (or `KAGGLE_API_TOKEN`) outside the repository.
- **Gitignore:** `data/*` (with `!data/.gitkeep`) is configured in `.gitignore`, ensuring `data/raw/creditcard.csv` and generated reports are never committed to Git.
- **Schema Integrity:** Never merge datasets with incompatible schemas, and never fabricate records if acquisition fails.
