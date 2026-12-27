"""Column-level identifier classification and removal specification."""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class TableIdentifierPolicy:
    """Documents how each column in a normalized table is handled by Privacy Shield."""

    table_name: str
    pseudonymized_columns: Dict[str, Tuple[str, str]]  # raw_col -> (secure_col, domain)
    removed_personal_columns: Tuple[str, ...]
    removed_birthdate_columns: Tuple[str, ...]
    shifted_date_columns: Tuple[str, ...]
    preserved_clinical_columns: Tuple[str, ...]


IDENTIFIER_POLICIES: Dict[str, TableIdentifierPolicy] = {
    "patients": TableIdentifierPolicy(
        table_name="patients",
        pseudonymized_columns={"Id": ("patient_id", "patient")},
        removed_personal_columns=(
            "SSN",
            "DRIVERS",
            "PASSPORT",
            "PREFIX",
            "FIRST",
            "LAST",
            "SUFFIX",
            "MAIDEN",
            "ADDRESS",
            "CITY",
            "COUNTY",
            "ZIP",
            "BIRTHPLACE",
            "LAT",
            "LON",
        ),
        removed_birthdate_columns=("BIRTHDATE",),
        shifted_date_columns=("DEATHDATE",),
        preserved_clinical_columns=(
            "MARITAL",
            "RACE",
            "ETHNICITY",
            "GENDER",
            "STATE",
            "HEALTHCARE_EXPENSES",
            "HEALTHCARE_COVERAGE",
            "death_status",
        ),
    ),
    "conditions": TableIdentifierPolicy(
        table_name="conditions",
        pseudonymized_columns={
            "PATIENT": ("patient_id", "patient"),
            "ENCOUNTER": ("encounter_id", "encounter"),
        },
        removed_personal_columns=(),
        removed_birthdate_columns=(),
        shifted_date_columns=("START", "STOP"),
        preserved_clinical_columns=(
            "CODE",
            "DESCRIPTION",
            "is_ongoing",
            "stop_status",
        ),
    ),
    "medications": TableIdentifierPolicy(
        table_name="medications",
        pseudonymized_columns={
            "PATIENT": ("patient_id", "patient"),
            "PAYER": ("payer_id", "payer"),
            "ENCOUNTER": ("encounter_id", "encounter"),
        },
        removed_personal_columns=(),
        removed_birthdate_columns=(),
        shifted_date_columns=("START", "STOP"),
        preserved_clinical_columns=(
            "CODE",
            "DESCRIPTION",
            "BASE_COST",
            "PAYER_COVERAGE",
            "DISPENSES",
            "TOTALCOST",
            "REASONCODE",
            "REASONDESCRIPTION",
            "is_ongoing",
            "stop_status",
            "normalized_generic_name",
            "normalized_ingredients",
            "is_combination",
            "medication_mapping_status",
        ),
    ),
    "observations": TableIdentifierPolicy(
        table_name="observations",
        pseudonymized_columns={
            "PATIENT": ("patient_id", "patient"),
            "ENCOUNTER": ("encounter_id", "encounter"),
        },
        removed_personal_columns=(),
        removed_birthdate_columns=(),
        shifted_date_columns=("DATE",),
        preserved_clinical_columns=(
            "CODE",
            "DESCRIPTION",
            "VALUE",
            "UNITS",
            "TYPE",
            "normalized_numeric_value",
            "canonical_unit",
            "unit_was_converted",
            "unit_status",
        ),
    ),
}
