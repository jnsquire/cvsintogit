"""cvsintogit: CVS/RCS to Git history reconstruction."""

from .audit_report import write_audit_csv, write_audit_json
from .config import AuditThresholds, HeuristicConfig, PathNormalizationConfig
from .ingest import PushIngestor
from .models import RevisionTuple, RcsRevision, Review, CommitGroup
from .protocols import (
    CvsFileProtocol,
    CvsRevisionProtocol,
    ReviewProtocol,
    ReviewTupleProtocol,
)
from .overrides_db import OverridesStore
from .resolver import resolve_commit_groups
from .git_writer import write_git_history

__all__ = [
    "AuditThresholds",
    "HeuristicConfig",
    "PathNormalizationConfig",
    "RevisionTuple",
    "RcsRevision",
    "Review",
    "CommitGroup",
    "CvsFileProtocol",
    "CvsRevisionProtocol",
    "ReviewProtocol",
    "ReviewTupleProtocol",
    "PushIngestor",
    "OverridesStore",
    "resolve_commit_groups",
    "write_git_history",
    "write_audit_csv",
    "write_audit_json",
]
