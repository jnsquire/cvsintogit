from __future__ import annotations

from pathlib import PurePosixPath


def normalize_path(path: str, *, case_sensitive: bool = True) -> str:
    """Normalize CVS/RCS paths to a canonical POSIX form."""
    path = path.replace("\\", "/").strip()
    if path.startswith("./"):
        path = path[2:]
    normalized = str(PurePosixPath(path))
    if not case_sensitive:
        return normalized.casefold()
    return normalized
