from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditThresholds:
    """Thresholds for anomaly reporting and heuristic limits."""

    time_window_minutes: int = 30
    max_files_per_commit: int = 200
    max_revisions_per_commit: int = 500


@dataclass(frozen=True)
class HeuristicConfig:
    """Heuristic controls used when review links are missing."""

    allow_cross_branch_unification: bool = True


@dataclass(frozen=True)
class PathNormalizationConfig:
    """Options for path normalization."""

    case_sensitive: bool = True
