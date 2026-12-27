# HEALTH KAVACH AI — Judge Demonstration Guide (5–7 Minutes)

> **Product:** HEALTH KAVACH AI — Clinical Data Intelligence Platform  
> **Tagline:** *"Protecting Data. Empowering Research."*

---

## Before You Start (30 Seconds)

Ensure both servers are running in separate PowerShell terminals inside `CLINIQ-AI/`:
- Backend: `cd backend; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
- Frontend: `cd frontend; npm.cmd run dev`
- Open `http://127.0.0.1:5173/` in the browser.

---

## Part 1 — Introduction (Overview Dashboard `/`, ~45s)

- **Show:** The **Overview Dashboard** and the `FastAPI Online` badge in the top right.
- **Say:**
  > "Healthcare datasets often mix direct patient identifiers with messy clinical records—timestamps, duplicate rows, and inconsistent lab units. We built **HEALTH KAVACH AI** to turn raw EHR exports into a clean, privacy-protected DuckDB warehouse that researchers can query safely without ever touching patient identities. Everything on this dashboard is live from our FastAPI backend and DuckDB—nothing is hardcoded."
- **Point out:** The 4 KPI cards (Ingested, Normalized, Secure records, Research Engine Ready) and the dataset bar chart.

---

## Part 2 — Data Pipeline (`/pipeline`, ~45s)

- **Click:** **Data Pipeline** in the dark navy sidebar.
- **Say:**
  > "Our pipeline runs in four distinct stages with transactional promotion in DuckDB: Ingestion, Normalization, Privacy Shield, and Research Intelligence. We stream large CSVs like the 233 MB `observations.csv` in 25,000-row chunks so memory stays bounded, validate every patient reference and calendar date, and enforce exact row accounting: Input Rows equals Accepted plus Rejected."

---

## Part 3 — Data Quality (`/quality`, ~45s)

- **Click:** **Data Quality** in the sidebar.
- **Say:**
  > "In Phase 2, we standardize timestamps to calendar `YYYY-MM-DD` without timezone conversion, remove only exact source duplicates—catching 1,249 exact duplicates in `observations.csv` while preserving legitimate repeated lab tests—and normalize units per LOINC code, including converting HbA1c `mmol/mol` to `%` using the exact hackathon formula. Unverified medications are flagged as `unresolved` rather than guessed, and every quality score has a documented formula right on screen."

---

## Part 4 — Privacy Shield (`/privacy`, ~60s)

- **Click:** **Privacy Shield** in the sidebar.
- **Say:**
  > "Before any researcher can query the data, Phase 3 applies HMAC-SHA256 pseudonymization using an external environment secret with domain separation for patients, encounters, and payers. We calculate age at first metformin exposure from the original unshifted birth date, cap it at 90, remove all birth dates and personal identifiers, and shift each patient's dates by a secret per-patient offset. Finally, our automated Leak Scan checks every `secure_*` table and report file—0 leaks found—and verifies that the research answer is invariant under date shifting."

---

## Part 5 — Research Explorer (`/research`, ~60s)

- **Click:** **Research Explorer** in the sidebar.
- **Say:**
  > "Here is the hackathon challenge question, executed live against the `secure_*` DuckDB tables. We match Type 2 diabetes (SNOMED `44054006`) on any date, find each patient's earliest verified metformin `START` date (including combination drugs), require age 18 or older, and check for at least one HbA1c (`4548-4`) strictly greater than `5.7%` on a strictly later calendar day."
- **Point out:** The dynamically computed result (**66** qualifying distinct patients), the cohort funnel chart, the suppressed `< 10` exclusion categories, and the "How Was This Calculated?" panel.

---

## Part 6 — Query Studio (`/query-studio`, ~60s)

- **Click:** **Query Studio** in the sidebar.
- **Demo 1 (Permitted):** Click the **Metformin Cohort** preset and click **Execute Safe Aggregate Query** -> shows **215** distinct patients.
- **Demo 2 (Suppression):** Switch to **Diagnosis (SNOMED Code)**, enter `999999999`, and click **Execute Safe Aggregate Query** -> shows the amber **Privacy Disclosure Suppression** banner (`< 10` patients, count hidden).
- **Say:**
  > "Researchers can explore diagnoses, medications, and labs using allowlisted parameters only—no raw SQL. Any cohort under 10 patients is suppressed, and our Query Ledger blocks narrow subtraction queries that could reveal a small group."

---

## Part 7 — Audit & Trust + Conclusion (`/audit`, ~45s)

- **Click:** **Audit & Trust** in the sidebar.
- **Say:**
  > "Every pipeline run produces PII-free JSON and CSV audit trails, and every query is logged by SHA-256 fingerprint in our persistent Query Ledger. We also clearly document our system's limitations—such as heuristic differencing protection versus formal differential privacy. HEALTH KAVACH AI combines clinical correctness, strict privacy engineering, and full transparency in one command-ready platform."
