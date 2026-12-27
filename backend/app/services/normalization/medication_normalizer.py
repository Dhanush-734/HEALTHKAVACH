"""Medication terminology normalization engine with versioned RxNorm mappings."""

from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Tuple

MEDICATION_MAPPING_VERSION = "1.0.0"

# Verified RxNorm Code -> (normalized_generic_name, tuple_of_ingredients)
VERIFIED_RXNORM_MAPPINGS: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "860975": ("metformin", ("metformin",)),
    "860974": ("metformin", ("metformin",)),
    "861004": ("metformin", ("metformin",)),
    "861007": ("metformin", ("metformin",)),
    "314076": ("lisinopril", ("lisinopril",)),
    "314077": ("lisinopril", ("lisinopril",)),
    "310798": ("hydrochlorothiazide", ("hydrochlorothiazide",)),
    "308136": ("amlodipine", ("amlodipine",)),
    "197361": ("amlodipine", ("amlodipine",)),
    "314231": ("simvastatin", ("simvastatin",)),
    "312961": ("simvastatin", ("simvastatin",)),
    "106892": (
        "insulin human isophane / regular insulin human",
        ("insulin human isophane", "regular insulin human"),
    ),
    "205923": ("epoetin alfa", ("epoetin alfa",)),
    "705129": ("nitroglycerin", ("nitroglycerin",)),
    "855332": ("warfarin", ("warfarin",)),
    "197604": ("digoxin", ("digoxin",)),
    "897718": ("verapamil", ("verapamil",)),
    "309362": ("clopidogrel", ("clopidogrel",)),
    "895994": ("fluticasone propionate", ("fluticasone propionate",)),
    "2123111": ("albuterol", ("albuterol",)),
    "1736854": ("cisplatin", ("cisplatin",)),
    "583214": ("paclitaxel", ("paclitaxel",)),
    "896209": (
        "fluticasone propionate / salmeterol",
        ("fluticasone propionate", "salmeterol"),
    ),
    "313782": ("acetaminophen", ("acetaminophen",)),
    "313988": ("furosemide", ("furosemide",)),
    "1734340": ("etoposide", ("etoposide",)),
    "849574": ("naproxen", ("naproxen",)),
    "200033": ("carvedilol", ("carvedilol",)),
    "562251": ("amoxicillin / clavulanate", ("amoxicillin", "clavulanate")),
    "979492": ("losartan", ("losartan",)),
    "1804799": ("alteplase", ("alteplase",)),
    "1043400": (
        "acetaminophen / dextromethorphan / doxylamine",
        ("acetaminophen", "dextromethorphan", "doxylamine"),
    ),
}

_RXNORM_CODE_RE = re.compile(r"^\d{3,10}$")
_DOSE_SPLIT_RE = re.compile(
    r"\s+\d+(?:\.\d+)?\s*(?:MG|MCG|G|ML|UNT|ACTUAT|HR|MEQ|%)(?:/[A-Z]+)?\b",
    re.IGNORECASE,
)
_LEADING_QTY_RE = re.compile(
    r"^(?:\d+(?:\.\d+)?\s*(?:HR|ML|ACTUAT|PACK|NDA\d+)\s+)+",
    re.IGNORECASE,
)
_BRACKET_BRAND_RE = re.compile(r"\[[^\]]+\]")
_SALT_SUFFIXES = (
    " hydrochloride",
    " hydrobromide",
    " sodium",
    " potassium",
    " succinate",
    " tartrate",
    " maleate",
    " mesylate",
    " sulfate",
)


@dataclass(frozen=True)
class MedicationNormalizationResult:
    """Result of normalizing a medication code + description."""

    normalized_generic_name: Optional[str]
    ingredients: Tuple[str, ...]
    is_combination: bool
    mapping_status: str  # "mapped_rxnorm" | "mapped_parsed" | "unresolved"
    unresolved_reason: Optional[str] = None


def _clean_ingredient(segment: str) -> str:
    """Extract canonical generic ingredient name from an RxNorm clinical drug segment."""
    text = _BRACKET_BRAND_RE.sub("", segment).strip()
    text = _LEADING_QTY_RE.sub("", text).strip()
    parts = _DOSE_SPLIT_RE.split(text, maxsplit=1)
    candidate = parts[0].strip().lower()
    for suffix in _SALT_SUFFIXES:
        if candidate.endswith(suffix):
            candidate = candidate[: -len(suffix)].strip()
            break
    candidate = re.sub(r"\s+", " ", candidate)
    return candidate


def normalize_medication(
    code: Optional[str],
    description: Optional[str],
) -> MedicationNormalizationResult:
    """Normalize a medication using verified RxNorm mappings first, then standard RxNorm syntax.

    Never invents mappings for unknown codes or non-standard descriptions.
    """
    raw_code = "" if code is None else code.strip()
    raw_desc = "" if description is None else description.strip()

    if not raw_code or not raw_desc:
        return MedicationNormalizationResult(
            normalized_generic_name=None,
            ingredients=(),
            is_combination=False,
            mapping_status="unresolved",
            unresolved_reason="Missing medication code or description.",
        )

    if raw_code in VERIFIED_RXNORM_MAPPINGS:
        generic_name, ingredients = VERIFIED_RXNORM_MAPPINGS[raw_code]
        return MedicationNormalizationResult(
            normalized_generic_name=generic_name,
            ingredients=ingredients,
            is_combination=len(ingredients) > 1,
            mapping_status="mapped_rxnorm",
        )

    # Require a valid numeric RxNorm code and structured clinical drug strength/form
    if not _RXNORM_CODE_RE.match(raw_code):
        return MedicationNormalizationResult(
            normalized_generic_name=None,
            ingredients=(),
            is_combination=False,
            mapping_status="unresolved",
            unresolved_reason="Non-RxNorm medication code format.",
        )

    if not _DOSE_SPLIT_RE.search(raw_desc):
        return MedicationNormalizationResult(
            normalized_generic_name=None,
            ingredients=(),
            is_combination=False,
            mapping_status="unresolved",
            unresolved_reason="Description lacks verifiable RxNorm dose/form structure.",
        )

    # Split combination ingredients cleanly (ignoring 'MG/ML', 'MG/ACTUAT' unit slashes)
    # In RxNorm, combination ingredients are separated by ' / '
    segments = [seg.strip() for seg in raw_desc.split(" / ") if seg.strip()]
    ingredients: List[str] = []
    for seg in segments:
        cleaned = _clean_ingredient(seg)
        if cleaned and cleaned not in ingredients:
            ingredients.append(cleaned)

    if not ingredients:
        return MedicationNormalizationResult(
            normalized_generic_name=None,
            ingredients=(),
            is_combination=False,
            mapping_status="unresolved",
            unresolved_reason="Could not extract generic ingredient from RxNorm description.",
        )

    generic_name = " / ".join(ingredients)
    return MedicationNormalizationResult(
        normalized_generic_name=generic_name,
        ingredients=tuple(ingredients),
        is_combination=len(ingredients) > 1,
        mapping_status="mapped_parsed",
    )
