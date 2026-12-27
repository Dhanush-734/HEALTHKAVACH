# HEALTH KAVACH AI — Design & Limitations Report

**Project:** HEALTH KAVACH AI — Clinical Data Intelligence Platform (*"Protecting Data. Empowering Research."*)  
**Event:** Dumroo Hackathon 2026 (Problem 3 · Mini Clinical Data Platform)

---

## 1. Architecture Summary

HEALTH KAVACH AI separates responsibilities into 8 layers: React presentation (`frontend/src/`), FastAPI HTTP & Pydantic contracts (`backend/app/api/`), chunked CSV ingestion (`services/ingestion/`), clinical normalization & quality (`services/normalization/`), Privacy Shield (`services/privacy/`), aggregate research & disclosure control (`services/research/`), DuckDB storage (`services/database/`), and redacted audit logging (`services/audit/`).

## 2. Key Design Decisions

- **Immutable Staging-to-Target Promotion**: Each stage (`raw_*`, `norm_*`, `secure_*`) writes to staging tables first and promotes atomically inside a DuckDB `BEGIN TRANSACTION ... COMMIT` block. Failed runs never corrupt previously promoted tables, and repeated runs are idempotent.
- **Chunked Streaming**: CSVs are read in 25,000-row chunks and DuckDB cursors stream via `fetchmany(25000)` to keep memory bounded on 1.89M+ rows.
- **Externalized Secret**: `CLINIQ_HMAC_SECRET` is read strictly from environment configuration, never hardcoded or stored in DuckDB.

## 3. Data-Processing & Privacy Model

- **Dates**: Standardized to calendar `YYYY-MM-DD` without timezone conversion.
- **Duplicates**: Exact-row deduplication using 128-bit `blake2b` over all original source columns (removing 1,249 exact duplicates in `observations.csv` while preserving repeated measurements).
- **Units & Medications**: HbA1c (`4548-4`) converts `mmol/mol` -> `%` via `0.09148 * value + 2.152`; Globulin (`10834-0`) converts `g/L` -> `g/dL`; eGFR (`33914-3`) and transaminases/ALP standardize equivalent UCUM labels. Medications map via verified RxNorm codes and structured clinical-drug parsing, preserving combination ingredients.
- **Privacy Shield**: Domain-separated HMAC-SHA256 pseudonyms (`PAT_`, `ENC_`, `PAY_`), removal of 15 personal columns + `BIRTHDATE`, true calendar age calculation at first metformin capped at 90, secret per-patient day shifting (`[-365, +365]`), and automated leak scanning across `secure_*` tables and `reports/`.

## 4. Research Methodology & Validation

- **Challenge Answer**: Counts distinct `patient_id` with SNOMED `44054006` (`Diabetes`, any date), earliest verified metformin `START` date, `age_at_first_metformin >= 18`, and >= 1 HbA1c (`4548-4`, `%`) `> 5.7` on a strictly later calendar day.
- **Independent Verification**: A standalone pure-Python reference implementation reading raw CSVs directly is compared against the production `secure_*` SQL query (`66 == 66` on the hackathon dataset, `10 == 10` on synthetic edge-case cohorts).

## 5. Known Limitations & Omissions

- **Unresolved Medication Mappings**: `1,487` of `371,210` medication rows lack a verified RxNorm code or standard clinical drug strength/form structure and are classified as `unresolved` rather than guessed.
- **Differencing Protection**: `QueryLedger` enforces a minimum cohort threshold of `10`, limits demographic refinement to 1 dimension, and blocks small subtraction deltas (`< 10`). This is a conservative stateful heuristic guard, **not** formal differential privacy (no calibrated noise injection), and does not defend against collusion across ledger resets.
- **Pseudonymization vs. Anonymization**: Pseudonymized longitudinal records remain quasi-identifying; therefore, patient-level rows are never exposed via the API.
- **Omissions**: Multi-user authentication, formal differential privacy, and Vite bundle code-splitting were deferred to keep focus on data correctness, privacy invariants, and end-to-end reliability.

## 6. AI Log (How AI Assistance Was Used)

- **Used For**: Scaffolding the 8-layer modular architecture, writing boilerplate Pydantic schemas, React/Tailwind components, and synthetic unit/integration test fixtures.
- **What AI Caught / Fixed**: Initial DuckDB cursor reuse on the same connection caused an `IndexError` during chunked normalization (fixed by using independent `conn.cursor()` read cursors); a circular import between `database` and `ingestion` was resolved using `TYPE_CHECKING`; and a synthetic test assertion was corrected after verifying the exact qualifying patient count.
- **Human/Engineering Verification**: All clinical rules, date-shift invariance, leak scans, and independent reference parity (`66 == 66`) were verified deterministically via `pytest` and live dataset execution.
