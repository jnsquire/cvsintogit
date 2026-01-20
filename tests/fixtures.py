from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional


@dataclass(frozen=True)
class FakeCvsRevision:
    revision: str
    author: str
    timestamp: str
    branch: Optional[str] = None
    log_message: Optional[str] = None

    def parsed_timestamp(self) -> datetime:
        return datetime.fromisoformat(self.timestamp)


@dataclass(frozen=True)
class FakeCvsFile:
    path: str
    revisions: Iterable[FakeCvsRevision]


@dataclass(frozen=True)
class FakeReviewTuple:
    path: str
    revision: str


@dataclass(frozen=True)
class FakeReview:
    review_id: str
    revision_tuples: Iterable[FakeReviewTuple]
    submitted_at: Optional[datetime] = None
    summary: Optional[str] = None
