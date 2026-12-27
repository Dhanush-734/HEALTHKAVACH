# HEALTH KAVACH AI — One-Page Design, Limitations & AI Log

**Project:** HEALTH KAVACH AI — Clinical Data Intelligence Platform (*"Protecting Data. Empowering Research."*)  
**Event:** Dumroo Hackathon 2026 (Problem 3 · Mini Clinical Data Platform)  
**Repository:** [Dhanush-734/HEALTHKAVACH](https://github.com/Dhanush-734/HEALTHKAVACH)

---

## 1. Architecture & Key Design Decisions

HEALTH KAVACH AI separates concerns into 8 modular layers: React Command Center (`frontend/src/`), FastAPI HTTP & Pydantic contracts (`backend/app/api/`), chunked CSV ingestion (`services/ingestion/`), clinical normalization & quality scoring (`services/normalization/`), Privacy Shield (`services/privacy/`), aggregate research & disclosure guard (`services/research/`), DuckDB analytical storage (`services/database/`), and PII-redacted logging (`services/audit/`).

- **Atomic Staging-to-Target Promotion**: Each pipeline phase (`raw_*`, `norm_*`, `secure_*`) writes into staging tables first and promotes inside a DuckDB `BEGIN TRANSACTION ... COMMIT` block so failed runs never corrupt clean state and repeated runs remain idempotent.
- **Bounded Streaming**: Large CSVs (`observations.csv`, ~233 MB / 1.48M+ rows) process in 25,000-row chunks and stream via independent DuckDB cursors.
- **Externalized Secret**: `CLINIQ_HMAC_SECRET` is loaded strictly from environment configuration, never committed, logged, or stored in DuckDB.
- **Reusable Pipeline CLI**: `python run.py --data "<FOLDER>"` runs all stages on any compatible dataset folder without hardcoded paths, IDs, or answers.

## 2. Clinical Rules, Validation & Bonuses

- **Dates & Duplicates**: Calendar dates standardize to `YYYY-MM-DD` without timezone shifting; exact source duplicates are removed via `blake2b` row hashing (`1,249` removed in `observations.csv`) while retaining repeated measurements.
- **Units & Medications**: HbA1c (`4548-4`) converts `mmol/mol` -> `%` (`0.09148 * value + 2.152`); `1,487` non-standard drug strings are quarantined as `unresolved` rather than guessed.
- **Privacy Shield & Bonus Date Shifting**: Domain-separated HMAC-SHA256 pseudonyms (`PAT_`, `ENC_`, `PAY_`) replace direct identifiers, 15 personal fields + `BIRTHDATE` are stripped, true calendar age at first metformin is capped at `90`, and secret per-patient day shifts (`[-365, +365]`) preserve longitudinal order with verified research invariance (`66 == 66` against an independent raw-CSV Python reference).
- **Optional Feature of Our Own & Origin (*Where the Idea Came From*)**: We added an automated **Leak Detector**, a persistent SHA-256 **Query Ledger differencing defense**, and a **live 8-page React Command Center**. *Origin:* Pseudonymizing IDs and checking `< 10` cohorts once still leaves two real-world failure modes—stray identifiers leaking into audit artifacts and multi-query subtraction attacks narrowing down 1 patient—so we engineered automated leak scans, query-fingerprinting history, and full UI auditability so judges and clinicians can verify every stage without touching PII.

## 3. Limits & What We Left Out (and Why)

- **Heuristic Differencing Guard vs. Formal Differential Privacy**: `QueryLedger` enforces minimum threshold `10`, limits cross-filtering to 1 demographic dimension, and blocks small cohort deltas (`< 10`), but does **not** inject calibrated DP noise (omitted so exact challenge counts remain verifiable against the clinical spec).
- **Pseudonymization != Formal Anonymization**: Longitudinal patterns can remain quasi-identifying, so patient-level exports are disabled at the API boundary.
- **Unresolved Medications & Production Scope**: `1,487` ambiguous drug descriptions are conservatively excluded from metformin matching (`unresolved`); multi-user OAuth and frontend Vite bundle code-splitting were deferred to keep focus on data correctness, privacy invariants, and single-command reliability.

## 4. AI Log

- **What We Used AI For**: Scaffolding the 8-layer FastAPI + DuckDB + React/Tailwind project layout, Pydantic API contracts, synthetic unit/integration edge-case test fixtures, visual design polish, and drafting documentation.
- **What AI Got Wrong**:
  1. Initial chunked DuckDB normalization reused a single connection cursor, throwing an `IndexError` during concurrent fetch/insert (fixed by using dedicated `conn.cursor()` read cursors).
  2. Parallel dashboard API calls on Windows initially collided on DuckDB connection locks until serialized cleanly with `threading.RLock()` and `connect_read_only()` read connections.
  3. Initial UI styling clipped 7-digit record counts (`1,891,032`) at `1280px` laptop widths and cramped `100.0%` inside SVG quality rings until equal CSS grid tracks (`minmax(0,1fr)`), responsive padding, and wider ring radii (`r=32`) were adjusted.
  4. Initial Windows PowerShell and headless Chrome commands hit execution-policy blocks (`npm.ps1` -> `npm.cmd`) and DPI scaling mismatches (`--force-device-scale-factor=1`).
- **What We Changed or Rejected**:
  - Strictly rejected fake fallback stats, hardcoded challenge results, decorative unbacked charts, and forced guessing on ambiguous medication strings.
  - Added an independent pure-Python reference computation directly on the raw CSVs so every UI metric and SQL cohort count (`66`) is independently cross-verified.
