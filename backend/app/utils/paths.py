"""Safe path resolution helpers."""

from pathlib import Path


def resolve_project_path(raw_path: str, base_dir: Path) -> Path:
    """Resolve a relative or absolute path cleanly against base_dir."""
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate.resolve()
    return (base_dir / candidate).resolve()
