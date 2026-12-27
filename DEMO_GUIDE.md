# HEALTH KAVACH AI — Live Demo & Voiceover Script (3–5 Minutes)

> **Product:** HEALTH KAVACH AI — Clinical Data Intelligence Platform  
> **Tagline:** *"Protecting Data. Empowering Research."*  
> **Goal:** Answer the clinical research question dynamically (`66`), show privacy + date shifting + own bonus features, and prove the pipeline blocks bad inputs cleanly.

---

## Pre-Recording Setup (Two PowerShell Terminals)

1. **Terminal 1 — FastAPI Backend (`CLINIQ-AI/backend`):**
   ```powershell
   cd "c:\Users\ACER\Desktop\clinical data platform\CLINIQ-AI\backend"
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Terminal 2 — React Frontend (`CLINIQ-AI/frontend`):**
   ```powershell
   cd "c:\Users\ACER\Desktop\clinical data platform\CLINIQ-AI\frontend"
   npm.cmd run dev
   ```
3. Keep a **3rd Terminal** ready in `CLINIQ-AI\` for running the quick 1.75-second bad-input test suite during Part 6.
4. Open Chrome at `http://127.0.0.1:5173/` (Overview Dashboard).

---

## Part 1 — Hook & Overview Dashboard (`/`, ~40s)

- **On Screen:** Overview Dashboard showing the 4 KPI cards (`1,891,032` Input, `1,889,783` Normalized, `1,889,783` Secure, `1,249` Duplicates Removed), the 4 pastel cards, and `Platform Ready`.
- **Voiceover:**
  > "Hi judges! Raw hospital CSV exports are messy and sensitive—they combine real patient names, SSNs, and birth dates with mixed timestamps, exact duplicates, and inconsistent lab units. We built **HEALTH KAVACH AI** — *Protecting Data. Empowering Research.* — a single-command clinical data platform that turns raw exports into a privacy-shielded DuckDB warehouse researchers can safely query. Everything on this screen comes live from our FastAPI backend—no patient record or result is hardcoded."

---

## Part 2 — Clinical Data Pipeline & Data Quality (`/pipeline` & `/quality`, ~50s)

- **Action:** Click **Data Pipeline** in the left sidebar (`Stage 1` -> `Stage 2` -> `Stage 3` -> `Stage 4`), click any stage card to show the **Stage Details** panel updating, then click **Data Quality**.
- **Voiceover:**
  > "In **Data Pipeline**, data moves atomically across four transactional DuckDB stages: Ingestion streams 1.89 million rows in 25,000-row chunks while tracking every rejection safely without PII. Normalization converts timestamps to exact calendar dates without timezone drift, strips 1,249 exact observation duplicates while preserving repeat labs, and converts 27,443 lab units—including HbA1c `mmol/mol` to percent using the exact challenge formula. We also refuse to guess on 1,487 ambiguous medication strings, flagging them as `unresolved` instead."

---

## Part 3 — Privacy Shield & Date Shifting (`/privacy`, ~45s)

- **Action:** Click **Privacy Shield** in the sidebar; point to `Leak Scan Passed (0 findings)` and validation pills.
- **Voiceover:**
  > "In **Privacy Shield**, all 3,539 patients are pseudonymized with domain-separated HMAC-SHA256 using an external secret never stored in the database. True age at first metformin is calculated before stripping all birth dates and 15 direct identifier columns, and capped at 90. Every patient's dates then receive a consistent secret day shift across all four tables so timelines stay intact without changing research answers. Finally, our automated **Leak Scan** audits every output table and report file with zero leaks."

---

## Part 4 — Answering the Challenge Research Question (`/research`, ~45s)

- **Action:** Click **Research Explorer** in the sidebar; highlight **66** and the `382 -> 215 -> 215 -> 66` funnel.
- **Voiceover:**
  > "Now let's answer the central challenge question live from the privacy-shielded DuckDB tables: *How many patients aged 18+ when they started metformin, with Type 2 diabetes, had at least one HbA1c above 5.7% after their first metformin date?* Starting from 382 Type 2 diabetes patients (SNOMED `44054006`), 215 had verified metformin and were 18 or older, and **66 distinct patients** had a later HbA1c strictly greater than 5.7%—excluding same-day tests. We cross-checked this against an independent raw-CSV Python reference, matching **66 equals 66** even after date shifting."

---

## Part 5 — Break Your Own Pipeline: UI & CLI Bad-Input Tests (`/query-studio` + Terminal, ~60s)

- **Action 1 (UI Safe Query + Suppression):** Click **Query Studio**, run the **Metformin Cohort** preset (`215` permitted), then switch to **Diagnosis (SNOMED Code)**, enter `999999999`, and click **Execute Safe Aggregate Query** to trigger the `< 10` **Privacy Disclosure Suppression** alert.
- **Voiceover (UI):**
  > "In **Query Studio**, researchers can run allowlisted aggregate queries without SQL access. First, querying metformin shows 215 patients cleanly. Next, trying to single out an uncommon code (`999999999`) triggers our minimum cohort threshold of 10—the count stays hidden, and our persistent Query Ledger also blocks narrow subtraction attacks."
- **Action 2 (Terminal Bad Inputs):** Switch to Terminal 3 in `CLINIQ-AI/` and run:
  ```powershell
  python -m pytest -v -k "invalid_date or unknown or hba1c_unit or disclosure or differencing or sql_injection or idempotency"
  ```
- **Voiceover (Terminal):**
  > "And to actively break our own pipeline, here are our automated synthetic bad-input tests running in under two seconds: rejecting impossible calendar dates, rejecting unknown patient references cleanly into PII-free rejection logs, validating wrong or incompatible HbA1c units, blocking small cohorts under 10, blocking subtraction differencing, and blocking SQL injection payloads—all 7 bad-input tests pass."

---

## Part 6 — Wrap-Up (`/audit`, ~20s)

- **Action:** Click **Audit & Trust** in the sidebar.
- **Voiceover:**
  > "Every run is reproducible via one command (`python run.py --data "<FOLDER>"`) with zero patient data in Git, full PII-free JSON/CSV audit trails, and documented limitations in our one-page report. Thank you for reviewing **HEALTH KAVACH AI**!"
