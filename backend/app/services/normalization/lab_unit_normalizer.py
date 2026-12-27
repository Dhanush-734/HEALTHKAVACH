"""Lab unit normalization engine with versioned per-LOINC canonical unit rules."""

from dataclasses import dataclass
from typing import Callable, Dict, Optional

UNIT_MAPPING_VERSION = "1.0.0"

ConverterFn = Callable[[float], float]


@dataclass(frozen=True)
class LoincUnitRule:
    """Canonical unit and verified unit conversions for a single LOINC code."""

    loinc_code: str
    canonical_unit: str
    converters: Dict[str, ConverterFn]


def _identity(val: float) -> float:
    return val


def _hba1c_mmol_mol_to_pct(val: float) -> float:
    """Critical Hackathon Rule: HbA1c (%) = 0.09148 * value + 2.152."""
    return round(0.09148 * val + 2.152, 6)


def _g_per_l_to_g_per_dl(val: float) -> float:
    return round(val * 0.1, 6)


# Verified per-LOINC canonical unit table
LOINC_UNIT_RULES: Dict[str, LoincUnitRule] = {
    "4548-4": LoincUnitRule(
        loinc_code="4548-4",
        canonical_unit="%",
        converters={
            "%": _identity,
            "mmol/mol": _hba1c_mmol_mol_to_pct,
        },
    ),
    "10834-0": LoincUnitRule(
        loinc_code="10834-0",
        canonical_unit="g/dL",
        converters={
            "g/dL": _identity,
            "g/L": _g_per_l_to_g_per_dl,
        },
    ),
    "33914-3": LoincUnitRule(
        loinc_code="33914-3",
        canonical_unit="mL/min/{1.73_m2}",
        converters={
            "mL/min/{1.73_m2}": _identity,
            "mL/min": _identity,
        },
    ),
    "1920-8": LoincUnitRule(
        loinc_code="1920-8",
        canonical_unit="U/L",
        converters={"U/L": _identity, "[iU]/L": _identity},
    ),
    "1742-6": LoincUnitRule(
        loinc_code="1742-6",
        canonical_unit="U/L",
        converters={"U/L": _identity, "[iU]/L": _identity},
    ),
    "6768-6": LoincUnitRule(
        loinc_code="6768-6",
        canonical_unit="U/L",
        converters={"U/L": _identity, "[iU]/L": _identity},
    ),
}

# Standard single-unit LOINC codes observed in the dataset
_SINGLE_UNIT_CODES: Dict[str, str] = {
    "10230-1": "%",
    "14959-1": "mg/g",
    "1751-7": "g/dL",
    "17861-6": "mg/dL",
    "18262-6": "mg/dL",
    "19123-9": "mg/dL",
    "1975-2": "mg/dL",
    "19926-5": "%",
    "2028-9": "mmol/L",
    "20505-4": "mg/dL",
    "20565-8": "mmol/L",
    "20570-8": "%",
    "2069-3": "mmol/L",
    "2075-0": "mmol/L",
    "2085-9": "mg/dL",
    "2093-3": "mg/dL",
    "21000-5": "fL",
    "2160-0": "mg/dL",
    "2276-4": "ug/L",
    "2339-0": "mg/dL",
    "2345-7": "mg/dL",
    "2498-4": "ug/dL",
    "2500-7": "ug/dL",
    "2502-3": "%",
    "2571-8": "mg/dL",
    "26453-1": "10*6/uL",
    "26464-8": "K/uL",
    "26515-7": "K/uL",
    "2708-6": "%",
    "2823-3": "mmol/L",
    "2857-1": "ng/mL",
    "2885-2": "g/dL",
    "29463-7": "kg",
    "2947-0": "mmol/L",
    "2951-2": "mmol/L",
    "3016-3": "m[IU]/L",
    "3024-7": "ng/dl",
    "30385-9": "%",
    "30428-7": "fL",
    "3094-0": "mg/dL",
    "32207-3": "fL",
    "32623-1": "fL",
    "33037-3": "mmol/L",
    "33728-7": "cm",
    "33756-8": "mm",
    "33762-6": "pg/mL",
    "38265-5": "{T-score}",
    "38483-4": "mg/dL",
    "39156-5": "kg/m2",
    "42719-5": "mg/dL",
    "4544-3": "%",
    "46240-8": "{count}",
    "49765-1": "mg/dL",
    "57905-2": "ng/mL",
    "5792-7": "mg/dL",
    "5797-6": "mg/dL",
    "5803-2": "pH",
    "5804-0": "mg/dL",
    "5811-5": "{nominal}",
    "59576-9": "%",
    "6075-6": "kU/L",
    "6082-2": "kU/L",
    "6085-5": "kU/L",
    "6095-4": "kU/L",
    "6106-9": "kU/L",
    "6158-0": "kU/L",
    "6189-5": "kU/L",
    "6206-7": "kU/L",
    "6246-3": "kU/L",
    "6248-9": "kU/L",
    "6273-7": "kU/L",
    "6276-0": "kU/L",
    "6298-4": "mmol/L",
    "6299-2": "mg/dL",
    "66519-0": "%",
    "66524-0": "%",
    "66529-9": "%",
    "66534-9": "%",
    "6690-2": "10*3/uL",
    "6833-8": "kU/L",
    "6844-5": "kU/L",
    "718-7": "g/dL",
    "71970-8": "units",
    "71972-4": "units",
    "72106-8": "{score}",
    "72514-3": "{score}",
    "7258-7": "kU/L",
    "74006-8": "kg",
    "75443-2": "{nominal}",
    "77606-2": "%",
    "777-3": "10*3/uL",
    "785-6": "pg",
    "786-4": "g/dL",
    "787-2": "fL",
    "788-0": "%",
    "789-8": "10*6/uL",
    "8302-2": "cm",
    "8310-5": "Cel",
    "84215-3": "{nominal}",
    "8462-4": "mm[Hg]",
    "8480-6": "mm[Hg]",
    "85343-2": "{#}",
    "85344-0": "{#}",
    "85352-3": "{#}",
    "8867-4": "/min",
    "89579-7": "pg/mL",
    "9279-1": "/min",
    "9843-4": "cm",
    "DALY": "a",
    "QALY": "a",
    "QOLS": "{score}",
}

for _code, _unit in _SINGLE_UNIT_CODES.items():
    LOINC_UNIT_RULES[_code] = LoincUnitRule(
        loinc_code=_code,
        canonical_unit=_unit,
        converters={_unit: _identity},
    )


@dataclass(frozen=True)
class UnitNormalizationResult:
    """Result of validating and normalizing an observation's value & unit."""

    is_valid: bool
    normalized_value_str: Optional[str]
    normalized_numeric_value: Optional[float]
    canonical_unit: Optional[str]
    was_converted: bool
    unit_status: str  # "canonical" | "converted" | "not_applicable" | "rejected_unknown_unit" | "rejected_invalid_numeric"
    reason: Optional[str] = None


def normalize_observation_unit(
    loinc_code: str,
    raw_value: Optional[str],
    raw_unit: Optional[str],
    obs_type: str,
) -> UnitNormalizationResult:
    """Normalize measurement units per LOINC code; reject unknown or incompatible units."""
    code = loinc_code.strip()
    unit = "" if raw_unit is None else raw_unit.strip()
    value_str = "" if raw_value is None else raw_value.strip()
    kind = obs_type.strip().lower()

    # Non-numeric text observations with blank units are valid and not applicable for unit conversion
    if kind != "numeric":
        return UnitNormalizationResult(
            is_valid=True,
            normalized_value_str=value_str if value_str else None,
            normalized_numeric_value=None,
            canonical_unit=unit if unit else None,
            was_converted=False,
            unit_status="not_applicable" if not unit else "canonical",
        )

    try:
        numeric_val = float(value_str)
    except ValueError:
        return UnitNormalizationResult(
            is_valid=False,
            normalized_value_str=None,
            normalized_numeric_value=None,
            canonical_unit=None,
            was_converted=False,
            unit_status="rejected_invalid_numeric",
            reason="Numeric observation has non-numeric VALUE.",
        )

    rule = LOINC_UNIT_RULES.get(code)
    if rule is None:
        return UnitNormalizationResult(
            is_valid=False,
            normalized_value_str=None,
            normalized_numeric_value=None,
            canonical_unit=None,
            was_converted=False,
            unit_status="rejected_unknown_unit",
            reason="LOINC code has no registered canonical unit rule.",
        )

    converter = rule.converters.get(unit)
    if converter is None:
        return UnitNormalizationResult(
            is_valid=False,
            normalized_value_str=None,
            normalized_numeric_value=None,
            canonical_unit=None,
            was_converted=False,
            unit_status="rejected_unknown_unit",
            reason=f"Unsupported or incompatible unit '{unit or '<BLANK>'}' for LOINC {code} (expected {rule.canonical_unit}).",
        )

    converted_val = converter(numeric_val)
    was_converted = unit != rule.canonical_unit
    formatted = str(converted_val) if was_converted else value_str

    return UnitNormalizationResult(
        is_valid=True,
        normalized_value_str=formatted,
        normalized_numeric_value=converted_val,
        canonical_unit=rule.canonical_unit,
        was_converted=was_converted,
        unit_status="converted" if was_converted else "canonical",
    )
