"""Verified metformin active-ingredient detection on secure_medications."""

METFORMIN_ACTIVE_INGREDIENT_SQL = """
    medication_mapping_status IN ('mapped_rxnorm', 'mapped_parsed')
    AND (
        LOWER(COALESCE(normalized_generic_name, '')) = 'metformin'
        OR list_contains(
            string_split(LOWER(COALESCE(normalized_ingredients, '')), '|'),
            'metformin'
        )
    )
"""

EARLIEST_METFORMIN_CTE = f"""
    first_metformin AS (
        SELECT
            patient_id,
            MIN(START) AS first_metformin_date
        FROM secure_medications
        WHERE {METFORMIN_ACTIVE_INGREDIENT_SQL}
          AND START IS NOT NULL
          AND START <> ''
        GROUP BY patient_id
    )
"""
