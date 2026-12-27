"""Query ledger and conservative cohort-differencing disclosure control."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from app.services.research.disclosure_guard import (
    DIFFERENCING_SUPPRESSION_MESSAGE,
    DisclosureGuard,
    ProtectedCount,
)

DisclosureDecision = Literal["permitted", "suppressed_threshold", "suppressed_differencing"]

DIFFERENCING_LIMITATIONS = (
    "Conservative stateful heuristic differencing guard (fingerprint tracking, "
    "filter-refinement depth limits, and pairwise subtraction-delta checks against "
    "recent permitted queries). This is NOT formal differential privacy (no Laplace/Gaussian "
    "noise injection) and does not defend against collusion across independent ledger resets."
)


@dataclass(frozen=True)
class LedgerEntry:
    """Non-PII audit entry for a single aggregate query."""

    timestamp_utc: str
    query_type: str
    base_target: str
    query_fingerprint: str
    refinement_keys: List[str]
    decision: DisclosureDecision
    suppressed: bool
    permitted_count_bucket: Optional[int] = None  # Only stored when >= min_threshold


class QueryLedger:
    """Persists safe query fingerprints and enforces conservative differencing rules."""

    def __init__(self, ledger_path: Path, min_threshold: int = 10) -> None:
        self.ledger_path = ledger_path
        self.guard = DisclosureGuard(min_threshold=min_threshold)

    @staticmethod
    def build_fingerprint(query_type: str, params: Dict[str, Any]) -> str:
        """Compute deterministic SHA-256 fingerprint of query parameters."""
        canonical = json.dumps({"query_type": query_type, "params": params}, sort_keys=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]

    def _load_entries(self) -> List[Dict[str, Any]]:
        if not self.ledger_path.exists() or not self.ledger_path.is_file():
            return []
        try:
            data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            return data.get("entries", []) if isinstance(data, dict) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_entries(self, entries: List[Dict[str, Any]]) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ledger_version": "1.0.0",
            "minimum_cohort_threshold": self.guard.min_threshold,
            "limitations": DIFFERENCING_LIMITATIONS,
            "entries": entries[-500:],
        }
        tmp = self.ledger_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.ledger_path)

    def evaluate_and_record(
        self,
        *,
        query_type: str,
        base_target: str,
        params: Dict[str, Any],
        refinement_keys: List[str],
        raw_count: int,
    ) -> Tuple[ProtectedCount, DisclosureDecision]:
        """Apply minimum-threshold + differencing checks, record to ledger, and return protected count."""
        fingerprint = self.build_fingerprint(query_type, params)
        entries = self._load_entries()

        # 1. Minimum threshold check first
        protected = self.guard.protect_count(raw_count)
        if protected.suppressed:
            decision: DisclosureDecision = "suppressed_threshold"
            self._append(entries, query_type, base_target, fingerprint, refinement_keys, decision, True, None)
            return protected, decision

        # 2. Differencing check against prior queries on the same base_target
        for prev in entries:
            if prev.get("query_type") != query_type or prev.get("base_target") != base_target:
                continue

            prev_fp = prev.get("query_fingerprint")
            if prev_fp == fingerprint:
                # Identical repeated query: preserve previous decision
                if prev.get("suppressed"):
                    decision = "suppressed_differencing"
                    self._append(entries, query_type, base_target, fingerprint, refinement_keys, decision, True, None)
                    return (
                        ProtectedCount(
                            count=None,
                            suppressed=True,
                            suppression_reason=DIFFERENCING_SUPPRESSION_MESSAGE,
                            minimum_threshold=self.guard.min_threshold,
                        ),
                        decision,
                    )
                continue

            # If a related query on the same target was previously suppressed, block narrowing refinements
            if prev.get("suppressed") and (refinement_keys or prev.get("refinement_keys")):
                decision = "suppressed_differencing"
                self._append(entries, query_type, base_target, fingerprint, refinement_keys, decision, True, None)
                return (
                    ProtectedCount(
                        count=None,
                        suppressed=True,
                        suppression_reason=DIFFERENCING_SUPPRESSION_MESSAGE,
                        minimum_threshold=self.guard.min_threshold,
                    ),
                    decision,
                )

            # Subtraction check: if one query is unrefined and the other is refined,
            # ensure their difference is not < min_threshold (which would expose a small subgroup).
            prev_refs = prev.get("refinement_keys") or []
            prev_count = prev.get("permitted_count_bucket")
            if prev_count is not None and (bool(refinement_keys) != bool(prev_refs)):
                delta = abs(int(prev_count) - raw_count)
                if 0 < delta < self.guard.min_threshold:
                    decision = "suppressed_differencing"
                    self._append(entries, query_type, base_target, fingerprint, refinement_keys, decision, True, None)
                    return (
                        ProtectedCount(
                            count=None,
                            suppressed=True,
                            suppression_reason=DIFFERENCING_SUPPRESSION_MESSAGE,
                            minimum_threshold=self.guard.min_threshold,
                        ),
                        decision,
                    )

        decision = "permitted"
        self._append(entries, query_type, base_target, fingerprint, refinement_keys, decision, False, raw_count)
        return protected, decision

    def _append(
        self,
        entries: List[Dict[str, Any]],
        query_type: str,
        base_target: str,
        fingerprint: str,
        refinement_keys: List[str],
        decision: DisclosureDecision,
        suppressed: bool,
        permitted_count: Optional[int],
    ) -> None:
        entry = LedgerEntry(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            query_type=query_type,
            base_target=base_target,
            query_fingerprint=fingerprint,
            refinement_keys=refinement_keys,
            decision=decision,
            suppressed=suppressed,
            permitted_count_bucket=permitted_count,
        )
        entries.append(asdict(entry))
        self._save_entries(entries)
