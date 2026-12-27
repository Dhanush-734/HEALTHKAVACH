"""Dataset schema definitions, required fields, and date column contracts (Phase 1)."""

from dataclasses import dataclass
from typing import Dict, Tuple

from app.models.dataset_contracts import DATASET_CONTRACTS, CsvTableContract


@dataclass(frozen=True)
class TableIngestionSpec:
    """Ingestion validation rules for a single clinical CSV table."""

    table_name: str
    filename: str
    columns: Tuple[str, ...]
    required_columns: Tuple[str, ...]
    date_columns: Tuple[str, ...]
    patient_id_column: str
    is_patient_master: bool = False


TABLE_SPECS: Tuple[TableIngestionSpec, ...] = (
    TableIngestionSpec(
        table_name="patients",
        filename="patients.csv",
        columns=DATASET_CONTRACTS[0].required_columns,
        required_columns=("Id", "BIRTHDATE"),
        date_columns=("BIRTHDATE", "DEATHDATE"),
        patient_id_column="Id",
        is_patient_master=True,
    ),
    TableIngestionSpec(
        table_name="conditions",
        filename="conditions.csv",
        columns=DATASET_CONTRACTS[1].required_columns,
        required_columns=("START", "PATIENT", "CODE", "DESCRIPTION"),
        date_columns=("START", "STOP"),
        patient_id_column="PATIENT",
    ),
    TableIngestionSpec(
        table_name="medications",
        filename="medications.csv",
        columns=DATASET_CONTRACTS[2].required_columns,
        required_columns=("START", "PATIENT", "CODE", "DESCRIPTION"),
        date_columns=("START", "STOP"),
        patient_id_column="PATIENT",
    ),
    TableIngestionSpec(
        table_name="observations",
        filename="observations.csv",
        columns=DATASET_CONTRACTS[3].required_columns,
        required_columns=("DATE", "PATIENT", "CODE", "DESCRIPTION", "VALUE", "TYPE"),
        date_columns=("DATE",),
        patient_id_column="PATIENT",
    ),
)

TABLE_SPEC_BY_FILENAME: Dict[str, TableIngestionSpec] = {
    spec.filename: spec for spec in TABLE_SPECS
}
