# HEALTH KAVACH AI — Technical Viva & Judge Q&A

---

### 1. Why React instead of Streamlit?
React + Vite + Tailwind CSS gives us full control over an enterprise SaaS layout (persistent dark navy sidebar, responsive grid, custom design tokens, client-side routing across 8 dedicated views, and clean loading/error/suppression states) without Streamlit's full-script rerun model or UI constraints.

### 2. Why FastAPI?
FastAPI provides automatic Pydantic request/response validation, strict parameter allowlisting, clean OpenAPI documentation (`/docs`), high-performance ASGI routing, and a clear boundary between HTTP contracts (`backend/app/schemas/`) and clinical/privacy services (`backend/app/services/`).

### 3. Why DuckDB?
DuckDB is an in-process columnar analytical database ideal for ~1.89M clinical rows on a single machine. It executes analytical joins and aggregations (`GROUP BY`, `MIN`, `COUNT(DISTINCT ...)`) in milliseconds, supports ACID transactions (`BEGIN TRANSACTION ... COMMIT`) for safe table promotion, and requires zero external database server setup.

### 4. Why chunk-based processing?
`observations.csv` alone is ~233 MB (1.48M rows). Streaming in 25,000-row chunks during CSV ingestion (`csv_loader.py`) and DuckDB `fetchmany(25000)` cursors during normalization and privacy transformation keeps peak RAM usage bounded and predictable, allowing the pipeline to scale to much larger datasets without running out of memory.

### 5. How are duplicates detected?
`ExactDuplicateDetector` (`duplicate_detector.py`) computes a deterministic 128-bit `blake2b` fingerprint over length-prefixed original source columns (excluding ingestion provenance). Only rows where **every** original column is identical are removed (`1,249` rows in `observations.csv`), preserving legitimate repeated clinical observations on the same patient/date with different values or timestamps.

### 6. How are medication names normalized?
`medication_normalizer.py` uses a versioned RxNorm lookup table (`VERIFIED_RXNORM_MAPPINGS`) first, and falls back to a deterministic RxNorm clinical-drug parser for numeric RxNorm codes with structured strength/form patterns (e.g., `MG`, `MCG`, `ACTUAT`). Descriptions that lack a valid RxNorm code or verifiable structure are marked `unresolved` rather than guessed.

### 7. How are combination medications handled?
In `medication_normalizer.py`, combination drugs separated by ` / ` (e.g., `Amoxicillin 250 MG / Clavulanate 125 MG Oral Tablet`) are split into individual cleaned ingredients, stored in `normalized_ingredients` (pipe-delimited, e.g., `amoxicillin|clavulanate`), and flagged with `is_combination = True`. The metformin detector checks both `normalized_generic_name` and `list_contains(string_split(normalized_ingredients, '|'), 'metformin')`.

### 8. How is HbA1c unit conversion performed?
`lab_unit_normalizer.py` defines canonical unit `%` for LOINC `4548-4`. Values already in `%` are preserved; values in `mmol/mol` are converted using `0.09148 * value + 2.152`. Any other unit on `4548-4` is rejected and logged in `normalization_audit.csv`. Unrelated LOINC codes never receive the HbA1c formula.

### 9. Why is the HbA1c date required to be strictly later?
Per the clinical question, we measure whether a patient had an elevated HbA1c **after** starting metformin. `cohort_builder.py` enforces `CAST(o.DATE AS DATE) > CAST(fm.first_metformin_date AS DATE)`, explicitly excluding same-day tests that may have been ordered before or at initiation.

### 10. How is age calculated?
`age_calculator.py` computes true calendar age in Phase 3 **before** date shifting and **before** `BIRTHDATE` removal: `ref.year - birth.year - ((ref.month, ref.day) < (birth.month, birth.day))`, using the patient's original `BIRTHDATE` and earliest metformin `START` date. Ages above 90 are capped at `90` (`age_capped_90 = True`).

### 11. What is HMAC-SHA256?
HMAC-SHA256 is a keyed cryptographic message authentication code. Using `CLINIQ_HMAC_SECRET` from the environment, the same input identifier always produces the same deterministic pseudonym (`PAT_...`), enabling cross-table joins without storing a reversible lookup table in DuckDB—while different secrets produce completely different pseudonyms.

### 12. Why use domain separation?
`hmac_identity.py` prepends a domain prefix (`patient:`, `encounter:`, `payer:`) before hashing. Even if a raw ID collided across domains, its `PAT_`, `ENC_`, and `PAY_` pseudonyms are cryptographically distinct, preventing cross-domain correlation.

### 13. Why is date shifting patient-specific?
`PatientDateShifter` derives one secret non-zero day offset (`[-365, +365]`) per patient using HMAC-SHA256 and applies it identically across all four tables (`DEATHDATE`, `START`, `STOP`, `DATE`). This preserves relative chronological intervals and same-day relationships for every patient while obscuring true calendar dates.

### 14. Does pseudonymization guarantee anonymity?
No. Longitudinal clinical trajectories (e.g., rare combinations of diagnoses, labs, and demographics) can remain quasi-identifying. That is why HEALTH KAVACH AI never exposes patient-level rows via the API and layers minimum-cohort suppression (`>= 10`) and differencing protection on top of `secure_*` tables.

### 15. How does minimum cohort suppression work?
`DisclosureGuard` (`disclosure_guard.py`) wraps every aggregate count (challenge result, stage metrics, exclusion counts, and Query Studio endpoints). If `raw_count < 10`, it sets `count = None`, `suppressed = True`, and returns a generic suppression message.

### 16. How does query differencing protection work?
`QueryLedger` (`query_ledger.py`) limits demographic refinements to at most 1 dimension (`gender` OR `state`), blocks refinements on targets that were previously suppressed, and suppresses refined queries whose subtraction delta against a prior unrefined permitted query on the same target is `< 10` (`0 < |count_a - count_b| < 10`).

### 17. Why is the query ledger persistent?
Persisting `reports/query_ledger.json` ensures that differencing checks and auditability survive backend restarts rather than resetting in memory on every process launch.

### 18. How was the challenge result independently verified?
In `tests/integration/test_research_phase4.py`, `independent_reference_challenge_count()` reads the raw CSVs directly in pure Python (without DuckDB, Phase 3 pseudonymization, or date shifting) and computes the challenge answer independently. On both synthetic cohorts (`10 == 10`) and the full hackathon dataset (`66 == 66`), the independent reference and production `secure_*` query match exactly.

### 19. What are the known limitations?
1. `QueryLedger` is a stateful heuristic differencing guard, not formal differential privacy (no calibrated noise injection).
2. `1,487` medication rows with non-standard descriptions remain `unresolved` and are excluded from metformin matching.
3. All validation uses synthetic data; pseudonymization is not a substitute for formal HIPAA/GDPR legal review.

### 20. What would you improve next?
- Add formal RxNorm/UMLS API or curated dictionary expansion to resolve the remaining `1,487` medication descriptions.
- Add role-based authentication and per-user query budgets for multi-researcher deployments.
- Add code-splitting on the Vite frontend bundle to reduce initial JS chunk size.
