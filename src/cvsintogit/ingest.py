from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from .config import PathNormalizationConfig
from .models import RcsRevision, Review, RevisionTuple
from .normalization import normalize_revision_tuple, normalize_tuple_set
from .protocols import CvsFileProtocol, CvsRevisionProtocol, ReviewProtocol


@dataclass
class PushIngestor:
    """Push-based ingestion for CVS file/revision containers."""

    path_config: PathNormalizationConfig = field(default_factory=PathNormalizationConfig)
    revisions: List[RcsRevision] = field(default_factory=list)
    reviews: List[Review] = field(default_factory=list)

    def push_file(self, cvs_file: CvsFileProtocol) -> None:
        for revision in cvs_file.revisions:
            self.push_revision(cvs_file, revision)

    def push_revision(self, cvs_file: CvsFileProtocol, cvs_revision: CvsRevisionProtocol) -> None:
        tuple_id = normalize_revision_tuple(
            RevisionTuple(path=cvs_file.path, revision=cvs_revision.revision),
            self.path_config,
        )
        timestamp = _coerce_timestamp(cvs_revision.timestamp)
        self.revisions.append(
            RcsRevision(
                tuple=tuple_id,
                author=cvs_revision.author,
                timestamp=timestamp,
                branch=cvs_revision.branch,
                log_message=cvs_revision.log_message,
            )
        )

    def get_revisions(self) -> List[RcsRevision]:
        return list(self.revisions)

    def push_review(self, review: ReviewProtocol) -> None:
        tuples = [
            RevisionTuple(path=t.path, revision=t.revision)
            for t in review.revision_tuples
        ]
        self.reviews.append(
            Review(
                review_id=review.review_id,
                revision_tuples=normalize_tuple_set(tuples, self.path_config),
                submitted_at=review.submitted_at,
                summary=review.summary,
            )
        )

    def get_reviews(self) -> List[Review]:
        return list(self.reviews)

    def clear(self) -> None:
        self.revisions.clear()
        self.reviews.clear()


def _coerce_timestamp(value: datetime | str) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)
