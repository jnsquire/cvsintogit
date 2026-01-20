from __future__ import annotations

import unittest
from dataclasses import dataclass
from datetime import datetime
from typing import cast

from cvsintogit.ingest import PushIngestor
from cvsintogit.protocols import CvsFileProtocol, ReviewProtocol
from tests.fixtures import FakeCvsFile, FakeCvsRevision, FakeReview, FakeReviewTuple


class PushIngestorTests(unittest.TestCase):
    def test_push_file_collects_revisions(self) -> None:
        revision = FakeCvsRevision(
            revision="1.2",
            author="alice",
            timestamp="2020-01-01T12:00:00",
            branch="MAIN",
            log_message="Fix issue",
        )
        cvs_file = FakeCvsFile(path="src\\foo.c", revisions=[revision])

        ingestor = PushIngestor()
        ingestor.push_file(cast(CvsFileProtocol, cvs_file))

        revisions = ingestor.get_revisions()
        self.assertEqual(len(revisions), 1)
        self.assertEqual(revisions[0].tuple.path, "src/foo.c")
        self.assertEqual(revisions[0].tuple.revision, "1.2")
        self.assertEqual(revisions[0].author, "alice")

    def test_push_review_collects_review(self) -> None:
        review = FakeReview(
            review_id="R-123",
            revision_tuples=[
                FakeReviewTuple(path="lib\\bar.c", revision="1.9"),
                FakeReviewTuple(path="lib\\baz.c", revision="1.3"),
            ],
            submitted_at=datetime(2020, 1, 2, 9, 30, 0),
            summary="Release review",
        )

        ingestor = PushIngestor()
        ingestor.push_review(cast(ReviewProtocol, review))

        reviews = ingestor.get_reviews()
        self.assertEqual(len(reviews), 1)
        stored = reviews[0]
        self.assertEqual(stored.review_id, "R-123")
        self.assertEqual(stored.submitted_at, review.submitted_at)
        self.assertEqual(stored.summary, "Release review")
        self.assertEqual(
            [t.path for t in stored.revision_tuples],
            ["lib/bar.c", "lib/baz.c"],
        )

    def test_push_revision_accepts_datetime(self) -> None:
        @dataclass(frozen=True)
        class LocalRevision:
            revision: str
            author: str
            timestamp: datetime
            branch: str | None = None
            log_message: str | None = None

        revision = LocalRevision(
            revision="1.1",
            author="bob",
            timestamp=datetime(2020, 2, 1, 12, 0, 0),
            branch="MAIN",
            log_message="init",
        )

        @dataclass(frozen=True)
        class LocalFile:
            path: str
            revisions: list[LocalRevision]

        cvs_file = LocalFile(path="src\\time.c", revisions=[revision])
        ingestor = PushIngestor()
        ingestor.push_file(cast(CvsFileProtocol, cvs_file))

        revisions = ingestor.get_revisions()
        self.assertEqual(revisions[0].timestamp, revision.timestamp)


if __name__ == "__main__":
    unittest.main()
