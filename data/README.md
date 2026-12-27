# CLINIQ AI — Data Storage Boundary

This directory defines the workspace boundary for downstream pipeline artifacts.

## Storage Separation Policy

1. **Raw Dataset (`CLINIQ_RAW_DATA_DIR`)**:
   - Remains external to the Git-tracked repository (e.g., `../coherent-clinical-data-csv`).
   - Read-only during ingestion; never modified or committed.
   - Required input files:
     - `patients.csv`
     - `conditions.csv`
     - `medications.csv`
     - `observations.csv`

2. **Processed Store (`data/processed/`)** *(Phase 1+)*:
   - Git-ignored local directory for normalized DuckDB analytical tables and rejected-row audit logs.

3. **Reports (`../reports/`)** *(Phase 1+)*:
   - Git-ignored aggregate-only pipeline summaries and validation outputs.

> **Phase 0 Status**: No clinical records are ingested, stored, or processed in Phase 0.
