from __future__ import annotations

from typing import Iterable, List, Tuple

from .audit import AuditIssue
from .config import AuditThresholds, HeuristicConfig
from .models import CommitGroup, RcsRevision, Review
from .overrides_db import OverridesStore
from .resolver import resolve_commit_groups
from .thresholds import load_thresholds


def run_pipeline(
    revisions: Iterable[RcsRevision],
    reviews: Iterable[Review],
    overrides: OverridesStore,
    thresholds: AuditThresholds | None = None,
    heuristics: HeuristicConfig | None = None,
) -> Tuple[List[CommitGroup], List[AuditIssue]]:
    if thresholds is None:
        thresholds = load_thresholds(overrides, AuditThresholds())
    if heuristics is None:
        heuristics = HeuristicConfig()
    return resolve_commit_groups(revisions, reviews, overrides, thresholds, heuristics)
