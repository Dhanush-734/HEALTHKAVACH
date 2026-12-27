# HEALTH KAVACH AI

**Clinical Data Intelligence Platform**  
*"Protecting Data. Empowering Research."*

> Built for **Dumroo Hackathon 2026** (Problem 3 · Healthcare — Mini Clinical Data Platform).

---

## 1. Problem Statement

Healthcare organizations and clinical researchers need to answer cohort-level questions across fragmented EHR tables (`patients`, `conditions`, `medications`, `observations`) without exposing patient identities, leaking small-cell counts, or corrupting clinical timelines. Raw exports frequently contain inconsistent date/timestamp formats, exact duplicate rows, heterogeneous lab units, and direct personal identifiers (SSNs, names, addresses, birth dates).

**Target Research Question:**
> *"How many patients aged 18 or over when they started metformin, with type 2 diabetes, had at least one HbA1c above 5.7% after their first metformin date?"*

---

## 2. What HEALTH KAVACH AI Does

HEALTH KAVACH AI is an end-to-end, modular clinical data engineering and privacy-safe research platform that:
1. **Ingests** raw clinical CSVs in memory-bounded chunks with full row accounting and PII-free rejection logging.
2. **Normalizes** calendar dates (`YYYY-MM-DD`), removes exact duplicates, standardizes RxNorm generic & combination medications, converts lab units (including HbA1c `mmol/mol` -> `%`), and computes transparent quality metrics.
3. **Protects Privacy** using HMAC-SHA256 deterministic pseudonymization, domain separation, personal identifier & birth-date removal, 90-year age capping, patient-level date shifting, and automated leak scanning.
4. **Serves Research Intelligence** via an aggregate-only FastAPI layer and a React Research Command Center with minimum-cohort suppression (`< 10` patients) and stateful differencing protection.

---

## 3. Architecture Overview

| Layer | Responsibility | Location |
| :--- | :--- | :--- |
| 1. Frontend Presentation | 8-page React Command Center, Recharts visualizations, Tailwind design system | `frontend/src/` |
| 2. FastAPI Application | Versioned HTTP API (`/api/v1/*`), Pydantic schemas, CORS, lifecycle | `backend/app/api/`, `backend/app/main.py` |
| 3. Data Ingestion | Chunked CSV streaming, schema/patient/date validation, rejection tracking | `backend/app/services/ingestion/` |
| 4. Data Normalization | Date extraction, exact-dup removal, RxNorm & LOINC unit normalization, quality | `backend/app/services/normalization/` |
| 5. Privacy & Security | HMAC-SHA256 pseudonyms, age calculation, date shifting, leak detection | `backend/app/services/privacy/`, `backend/app/core/security.py` |
| 6. Clinical Analytics | Challenge cohort engine, allowlisted aggregate queries, ledger & disclosure guard | `backend/app/services/research/` |
| 7. DuckDB Database | Staging & transactional promotion (`raw_*`, `norm_*`, `secure_*`) | `backend/app/services/database/` |
| 8. Audit & Monitoring | PII-redacted structured logging and operational audit events | `backend/app/services/audit/`, `backend/app/core/logging.py` |

---

## 4. Technology Stack

- **Backend**: Python 3.14, FastAPI, Pydantic / Pydantic Settings, Pandas, DuckDB
- **Frontend**: React 18, Vite 7, Tailwind CSS 3, React Router 7, Recharts, Lucide React, Framer Motion, Axios
- **Testing**: Pytest, HTTPX / FastAPI TestClient

---

## 5. Input Datasets (External to Git)

The pipeline expects a user-supplied folder containing four CSV files (Coherent Data Set, MITRE, CC BY 4.0):

| File | Purpose | Key Columns |
| :--- | :--- | :--- |
| `patients.csv` | Patient demographics & direct identifiers | `Id`, `BIRTHDATE`, `DEATHDATE`, `SSN`, `FIRST`, `LAST`, `ADDRESS`, `GENDER`, `STATE` |
| `conditions.csv` | Diagnoses with SNOMED codes | `PATIENT`, `ENCOUNTER`, `START`, `STOP`, `CODE`, `DESCRIPTION` |
| `medications.csv` | Prescriptions with RxNorm codes | `PATIENT`, `PAYER`, `ENCOUNTER`, `START`, `STOP`, `CODE`, `DESCRIPTION` |
| `observations.csv` | Lab results & measurements with LOINC codes | `PATIENT`, `ENCOUNTER`, `DATE`, `CODE`, `DESCRIPTION`, `VALUE`, `UNITS`, `TYPE` |

---

## 6. Ingestion & Normalization Process

- **Phase 1 (Ingestion)**: Streams CSVs in 25,000-row chunks, validates schemas, verifies `PATIENT` references against accepted `patients.csv` IDs, validates dates without mutation, logs any rejections safely to `reports/rejected_rows.csv` (no PII), and promotes `stg_*` -> `raw_*` transactionally in DuckDB.
- **Phase 2 (Normalization)**:
  - Extracts `YYYY-MM-DD` calendar dates without timezone conversion.
  - Removes only exact source duplicates (preserving repeated observations with distinct timestamps/values).
  - Normalizes medications via verified RxNorm mappings and structured clinical-drug parsing, preserving combination ingredients and flagging unverified entries as `unresolved`.
  - Normalizes LOINC lab units (e.g., HbA1c `4548-4` `mmol/mol` -> `%` via `0.09148 * value + 2.152`; `10834-0` `g/L` -> `g/dL`; `33914-3` `mL/min` -> `mL/min/{1.73_m2}`; `[iU]/L` -> `U/L`).
  - Preserves blank `STOP` as `ongoing` and blank `text` observation units as `not_applicable`.

---

## 7. Privacy Shield Design (Phase 3)

- **HMAC-SHA256 Pseudonymization**: Replaces `Id`/`PATIENT` (`PAT_*`), `ENCOUNTER` (`ENC_*`), and `PAYER` (`PAY_*`) using domain-separated HMAC-SHA256 keyed by `CLINIQ_HMAC_SECRET`. Clinical codes (`CODE`) remain un-pseudonymized.
- **Identifier & Birth-Date Removal**: Strips `SSN`, `DRIVERS`, `PASSPORT`, names, addresses, `BIRTHPLACE`, `LAT`/`LON`, and `BIRTHDATE` from `secure_patients`.
- **Age Calculation**: Computes true calendar age at earliest metformin `START` date using original unshifted dates, capped at `90`.
- **Patient-Level Date Shifting**: Applies one secret HMAC-derived non-zero day offset (`[-365, +365]`) per patient across all four tables, preserving chronological ordering and same-day ties.
- **Automated Leak Scan**: Scans `secure_*` DuckDB tables and `reports/` artifacts for any leaked source identifiers.

---

## 8. Research Question & Exact Calculation Rules (Phase 4)

- **Type 2 Diabetes**: `secure_conditions` where `CODE = '44054006'` and `DESCRIPTION = 'Diabetes'` on any date.
- **First Metformin Date**: Earliest `START` date in `secure_medications` where `medication_mapping_status IN ('mapped_rxnorm', 'mapped_parsed')` and `metformin` is the generic name or an ingredient in a verified combination drug.
- **Age >= 18**: `age_at_first_metformin >= 18` (90-year cap preserves `>= 18`).
- **HbA1c > 5.7%**: `secure_observations` where `CODE = '4548-4'`, `canonical_unit = '%'`, `normalized_numeric_value > 5.7`, and `CAST(DATE AS DATE) > CAST(first_metformin_date AS DATE)` (same-day HbA1c excluded).
- **Distinct Patient Count**: Each eligible `patient_id` is counted once.

---

## 9. API Endpoint Documentation

- `GET /api/v1/health` — Service status & dependency versions.
- `GET /api/v1/system/architecture` — 8-layer architecture & storage boundaries.
- `GET /api/v1/ingestion/status`, `/report`, `/files` — Ingestion progress & per-file accounting.
- `GET /api/v1/normalization/status`, `/report`, `/quality` — Normalization summary & quality formulas.
- `GET /api/v1/privacy/status`, `/report` — Privacy Shield status, leak scan & invariance checks.
- `GET /api/v1/research/status`, `/challenge-result`, `/explanation`, `/filters`, `/ledger` — Research challenge execution, methodology, allowlisted presets, and safe ledger metadata.
- `GET /api/v1/research/aggregate/diagnosis?code=44054006` — Aggregate patient count by SNOMED code.
- `GET /api/v1/research/aggregate/medication?generic_name=metformin` — Aggregate patient count by generic drug.
- `GET /api/v1/research/aggregate/lab?loinc_code=4548-4&operator=gt&value=5.7` — Aggregate patient count by LOINC code & threshold.

---

## 10. Setup & Execution (Windows PowerShell)

### Environment Configuration

```powershell
Copy-Item .env.example .env
```

Generate a cryptographically secure `CLINIQ_HMAC_SECRET` in PowerShell (never commit `.env` or paste the secret into docs):

```powershell
$secret = python -c "import secrets; print(secrets.token_hex(32))"
$env:CLINIQ_HMAC_SECRET = $secret
```

*(You may also place `CLINIQ_HMAC_SECRET=...` inside your local `.env` file, which is gitignored.)*

### Backend Setup

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend Setup

> Note: On Windows systems where PowerShell script execution policy blocks `npm.ps1`, use `npm.cmd`.

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173/` in your browser.

### One-Command Complete Pipeline Execution

From `CLINIQ-AI/` (with `CLINIQ_HMAC_SECRET` set in environment or `.env`):

```powershell
python run.py --data "..\coherent-clinical-data-csv"
```

This runs **Phase 1 (Ingestion) -> Phase 2 (Normalization) -> Phase 3 (Privacy Shield) -> Phase 4 (Research Challenge)** in sequence.  
Targeted stage flags are also available: `--validate-only`, `--ingest-only`, `--normalize-only`, `--privacy-only`, `--research-only`.

### Running Tests

```powershell
python -m pytest -v
```

### Expected Output Files (Git-Ignored)

- `data/processed/cliniq.duckdb` (`raw_*`, `norm_*`, `secure_*` tables)
- `reports/rejected_rows.csv`, `reports/ingestion_report.json`, `reports/ingestion_status.json`
- `reports/normalization_audit.csv`, `reports/normalization_report.json`, `reports/normalization_status.json`
- `reports/privacy_report.json`, `reports/privacy_status.json`
- `reports/research_report.json`, `reports/query_ledger.json`

---

## 11. Security, Privacy & Known Limitations

- `.env`, raw CSVs, DuckDB files, and generated JSON/CSV reports are excluded via `.gitignore`.
- **Minimum Cohort Threshold (`10`)**: Any count `< 10` is suppressed.
- **Differencing Guard Limitations**: `QueryLedger` implements a conservative stateful heuristic guard (not formal differential privacy with calibrated noise).
- **Pseudonymization**: Removes direct identifiers and shifts dates, but does not constitute formal HIPAA/GDPR anonymization certification on its own.
- **Unresolved Medications**: Non-standard medication descriptions (`1,487` rows in the hackathon dataset) are marked `unresolved` and excluded from metformin matching rather than guessed.

---

## 12. Single-Container Deployment (Docker / Hugging Face Spaces / Railway / Render)

`Dockerfile` packages the built React SPA (`frontend/dist`) and FastAPI backend on a single origin (default port `7860`, non-root UID `1000`, no raw data or `.env` baked into the image).

### Local Docker Build & Run (PowerShell)

```powershell
docker build -t health-kavach-ai .

$secret = python -c "import secrets; print(secrets.token_hex(32))"
docker run --rm -p 7860:7860 `
  -e CLINIQ_HMAC_SECRET="$secret" `
  -v "C:\Users\ACER\Desktop\clinical data platform\coherent-clinical-data-csv:/dataset:ro" `
  -v "health_kavach_data:/app/data/processed" `
  -v "health_kavach_reports:/app/reports" `
  health-kavach-ai
```

Open `http://127.0.0.1:7860/` — on first boot, `scripts/docker_entrypoint.py` detects `/dataset` + `CLINIQ_HMAC_SECRET`, executes `python run.py --data /dataset` into persistent storage, and starts Uvicorn serving both `/api/v1/*` and the SPA.

### Cloud Deploy (Render Blueprint / Railway / Hugging Face Spaces)

- **Render (`render.yaml` included):**
  1. In Render -> **New + -> Blueprint** (or **Web Service**), connect `Dhanush-734/HEALTHKAVACH` (`main`).
  2. Render detects `render.yaml` + `Dockerfile` (`plan: standard` >= 2 GB RAM, persistent disk at `/data`, `healthCheckPath: /api/v1/health`).
  3. Enter your generated `CLINIQ_HMAC_SECRET` when prompted (`python -c "import secrets; print(secrets.token_hex(32))"`).
  4. Once live, populate `/data` once by opening Render **Shell** with your external dataset path (without committing CSVs to Git):
     ```bash
     python run.py --data /tmp/coherent-clinical-data-csv
     ```
- **Railway (`railway.toml` included):**
  1. **New Project -> Deploy from GitHub repo** -> select `Dhanush-734/HEALTHKAVACH` (`railway.toml` sets `DOCKERFILE`, `/api/v1/health`, and `healthcheckTimeout = 360`).
  2. Select a **>= 2 GB RAM** service plan, attach a **Volume** mounted at `/data`, and set:
     - `CLINIQ_HMAC_SECRET` (secret)
     - `CLINIQ_DUCKDB_PATH=/data/cliniq.duckdb`
     - `CLINIQ_REPORTS_DIR=/data/reports`
     - `CLINIQ_PROCESSED_DATA_DIR=/data/processed`
  3. Run `python run.py --data <mounted_dataset_path>` once against the `/data` volume (stored persistently across redeploys).
- **Hugging Face Spaces (Docker SDK, 16 GB free RAM):** Uses `PORT=7860` and UID `1000` automatically. Set `CLINIQ_HMAC_SECRET` in Space *Secrets* and attach persistent storage at `/data` with `CLINIQ_DUCKDB_PATH=/data/cliniq.duckdb` and `CLINIQ_REPORTS_DIR=/data/reports`.
