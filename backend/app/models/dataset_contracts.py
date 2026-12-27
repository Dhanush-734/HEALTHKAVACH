"""Dataset schema contracts for raw CSV inputs (metadata only, no patient rows)."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class CsvTableContract:
    """Expected filename and header contract for a clinical CSV input."""

    filename: str
    required_columns: Tuple[str, ...]


DATASET_CONTRACTS: Tuple[CsvTableContract, ...] = (
    CsvTableContract(
        filename="patients.csv",
        required_columns=(
            "Id",
            "BIRTHDATE",
            "DEATHDATE",
            "SSN",
            "DRIVERS",
            "PASSPORT",
            "PREFIX",
            "FIRST",
            "LAST",
            "SUFFIX",
            "MAIDEN",
            "MARITAL",
            "RACE",
            "ETHNICITY",
            "GENDER",
            "BIRTHPLACE",
            "ADDRESS",
            "CITY",
            "STATE",
            "COUNTY",
            "ZIP",
            "LAT",
            "LON",
            "HEALTHCARE_EXPENSES",
            "HEALTHCARE_COVERAGE",
        ),
    ),
    CsvTableContract(
        filename="conditions.csv",
        required_columns=(
            "START",
            "STOP",
            "PATIENT",
            "ENCOUNTER",
            "CODE",
            "DESCRIPTION",
        ),
    ),
    CsvTableContract(
        filename="medications.csv",
        required_columns=(
            "START",
            "STOP",
            "PATIENT",
            "PAYER",
            "ENCOUNTER",
            "CODE",
            "DESCRIPTION",
            "BASE_COST",
            "PAYER_COVERAGE",
            "DISPENSES",
            "TOTALCOST",
            "REASONCODE",
            "REASONDESCRIPTION",
        ),
    ),
    CsvTableContract(
        filename="observations.csv",
        required_columns=(
            "DATE",
            "PATIENT",
            "ENCOUNTER",
            "CODE",
            "DESCRIPTION",
            "VALUE",
            "UNITS",
            "TYPE",
        ),
    ),
)

REQUIRED_DATASET_FILES: Tuple[str, ...] = tuple(
    contract.filename for contract in DATASET_CONTRACTS
)
