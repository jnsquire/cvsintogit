from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple


@dataclass(frozen=True)
class RevisionTuple:
    """Identity for a CVS revision: (path, revision)."""

    path: str
    revision: str


@dataclass(frozen=True)
class RcsRevision:
    """Parsed RCS revision data from rlog."""

    tuple: RevisionTuple
    author: str
    timestamp: datetime
    branch: Optional[str]
    log_message: Optional[str]


@dataclass(frozen=True)
class Review:
    """Review metadata linking revision tuples."""

    review_id: str
    revision_tuples: Tuple[RevisionTuple, ...]
    submitted_at: Optional[datetime] = None
    summary: Optional[str] = None


@dataclass
class CommitGroup:
    """Resolved commit grouping for Git emission."""

    commit_id: str
    revision_tuples: Tuple[RevisionTuple, ...]
    author: str
    timestamp: datetime
    message: str
    branch: Optional[str] = None
    parents: Tuple[str, ...] = field(default_factory=tuple)


TupleSet = Tuple[RevisionTuple, ...]
