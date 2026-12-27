"""Phase 0 security boundaries and configuration policy helpers."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SecurityBaseline:
    """Documents active Phase 0 security controls without overstating compliance."""

    env_gitignored: bool = True
    dataset_external_to_git: bool = True
    pii_logging_redaction_filter: bool = True
    min_cohort_threshold: int = 10
    ingestion_active: bool = False
    pseudonymization_active: bool = False


def is_path_within_directory(candidate: Path, parent: Path) -> bool:
    """Return True if candidate resolves inside parent directory."""
    try:
        candidate.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def is_default_secret_placeholder(value: str) -> bool:
    """Check whether a secret still uses an unconfigured placeholder."""
    normalized = value.strip().upper()
    return not normalized or normalized.startswith("CHANGE_ME")
