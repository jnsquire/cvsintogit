from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional, Protocol


class CvsRevisionProtocol(Protocol):
    revision: str
    author: str
    timestamp: datetime | str
    branch: Optional[str]
    log_message: Optional[str]


class CvsFileProtocol(Protocol):
    path: str
    revisions: Iterable[CvsRevisionProtocol]


class ReviewTupleProtocol(Protocol):
    path: str
    revision: str


class ReviewProtocol(Protocol):
    review_id: str
    revision_tuples: Iterable[ReviewTupleProtocol]
    submitted_at: Optional[datetime]
    summary: Optional[str]
