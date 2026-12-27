"""SNOMED diagnosis matching for Type 2 diabetes and allowlisted diagnosis queries."""

T2D_SNOMED_CODE = "44054006"
T2D_DESCRIPTION = "Diabetes"

T2D_DIAGNOSIS_CTE = f"""
    t2d_patients AS (
        SELECT DISTINCT patient_id
        FROM secure_conditions
        WHERE CODE = '{T2D_SNOMED_CODE}'
          AND DESCRIPTION = '{T2D_DESCRIPTION}'
    )
"""
