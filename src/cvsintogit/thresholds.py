from __future__ import annotations

from .config import AuditThresholds
from .overrides_db import OverridesStore


def load_thresholds(store: OverridesStore, defaults: AuditThresholds) -> AuditThresholds:
    time_window = store.get_threshold("time_window_minutes")
    max_files = store.get_threshold("max_files_per_commit")
    max_revs = store.get_threshold("max_revisions_per_commit")
    return AuditThresholds(
        time_window_minutes=int(time_window) if time_window else defaults.time_window_minutes,
        max_files_per_commit=int(max_files) if max_files else defaults.max_files_per_commit,
        max_revisions_per_commit=int(max_revs) if max_revs else defaults.max_revisions_per_commit,
    )
