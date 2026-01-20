from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cvsintogit.config import AuditThresholds, HeuristicConfig
from cvsintogit.models import RcsRevision, Review, RevisionTuple
from cvsintogit.overrides_db import OverridesStore
from cvsintogit.resolver import resolve_commit_groups
from cvsintogit.review_resolver import latest_review_wins


class ReviewResolverTests(unittest.TestCase):
    def test_latest_review_wins(self) -> None:
        tuple_set = (
            RevisionTuple(path="src\\foo.c", revision="1.1"),
            RevisionTuple(path="src\\bar.c", revision="1.2"),
        )
        older = Review(
            review_id="R-1",
            revision_tuples=tuple_set,
            submitted_at=datetime(2020, 1, 1, 10, 0, 0),
            summary="older",
        )
        newer = Review(
            review_id="R-2",
            revision_tuples=tuple_set,
            submitted_at=datetime(2020, 1, 2, 9, 0, 0),
            summary="newer",
        )

        result = latest_review_wins([older, newer])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].review_id, "R-2")


class OverridePrecedenceTests(unittest.TestCase):
    def test_override_beats_review(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/foo.c", revision="1.3"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 12, 0, 0),
                branch="MAIN",
                log_message="rlog message",
            )
        ]
        reviews = [
            Review(
                review_id="R-override",
                revision_tuples=(RevisionTuple(path="src/foo.c", revision="1.3"),),
                submitted_at=datetime(2020, 1, 1, 13, 0, 0),
                summary="review summary",
            )
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            store.set_commit_override(
                reviews[0].revision_tuples,
                author="override-author",
                message="override message",
                timestamp_iso="2020-01-01T14:00:00",
                branch="MAIN",
            )

            groups, audit = resolve_commit_groups(
                revisions,
                reviews,
                store,
                AuditThresholds(),
                HeuristicConfig(),
            )

        self.assertEqual(len(audit), 0)
        self.assertEqual(len(groups), 1)
        group = groups[0]
        self.assertEqual(group.author, "override-author")
        self.assertEqual(group.message, "override message")
        self.assertEqual(group.timestamp, datetime(2020, 1, 1, 14, 0, 0))


class HeuristicGroupingTests(unittest.TestCase):
    def test_time_window_splits_groups(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/alpha.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch="MAIN",
                log_message="alpha",
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/beta.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 12, 0, 0),
                branch="MAIN",
                log_message="beta",
            ),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = resolve_commit_groups(
                revisions,
                [],
                store,
                AuditThresholds(time_window_minutes=30),
                HeuristicConfig(),
            )

        self.assertEqual(len(groups), 2)
        self.assertEqual(len(audit), 0)

    def test_audit_thresholds_trigger(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/alpha.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch="MAIN",
                log_message="alpha",
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/beta.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 5, 0),
                branch="MAIN",
                log_message="beta",
            ),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = resolve_commit_groups(
                revisions,
                [],
                store,
                AuditThresholds(
                    time_window_minutes=60,
                    max_files_per_commit=1,
                    max_revisions_per_commit=1,
                ),
                HeuristicConfig(),
            )

        self.assertEqual(len(groups), 1)
        keys = {issue.key for issue in audit}
        self.assertIn("large_commit", keys)
        self.assertIn("large_commit_files", keys)

    def test_groups_split_by_author_and_branch_flag(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/a.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch="MAIN",
                log_message=None,
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/b.c", revision="1.1"),
                author="bob",
                timestamp=datetime(2020, 1, 1, 10, 5, 0),
                branch="DEV",
                log_message=None,
            ),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = resolve_commit_groups(
                revisions,
                [],
                store,
                AuditThresholds(time_window_minutes=30, max_files_per_commit=10, max_revisions_per_commit=10),
                HeuristicConfig(allow_cross_branch_unification=False),
            )

        self.assertEqual(len(audit), 0)
        self.assertEqual(len(groups), 2)
        self.assertTrue(all(group.branch is None for group in groups))


class ReviewMessagePriorityTests(unittest.TestCase):
    def test_rlog_message_preferred(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/foo.c", revision="1.4"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch="MAIN",
                log_message="rlog message wins",
            )
        ]
        reviews = [
            Review(
                review_id="R-msg",
                revision_tuples=(RevisionTuple(path="src/foo.c", revision="1.4"),),
                submitted_at=datetime(2020, 1, 1, 11, 0, 0),
                summary="review summary",
            )
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, _ = resolve_commit_groups(
                revisions,
                reviews,
                store,
                AuditThresholds(),
                HeuristicConfig(),
            )

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].message, "rlog message wins")


class ReviewTimestampFallbackTests(unittest.TestCase):
    def test_review_fallbacks_to_latest_revision_time(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/a.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 9, 0, 0),
                branch="MAIN",
                log_message=None,
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/b.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 9, 30, 0),
                branch="MAIN",
                log_message=None,
            ),
        ]
        reviews = [
            Review(
                review_id="R-time",
                revision_tuples=(
                    RevisionTuple(path="src/a.c", revision="1.1"),
                    RevisionTuple(path="src/b.c", revision="1.1"),
                ),
                submitted_at=None,
                summary="time fallback",
            )
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, _ = resolve_commit_groups(
                revisions,
                reviews,
                store,
                AuditThresholds(),
                HeuristicConfig(),
            )

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].timestamp, datetime(2020, 1, 1, 9, 30, 0))


class ReviewExpansionTests(unittest.TestCase):
    def test_review_expands_until_next_review(self) -> None:
        revisions = [
            RcsRevision(
                tuple=RevisionTuple(path="src/foo.c", revision="1.1"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch="MAIN",
                log_message="r1",
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/foo.c", revision="1.2"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 11, 0, 0),
                branch="MAIN",
                log_message="r2",
            ),
            RcsRevision(
                tuple=RevisionTuple(path="src/foo.c", revision="1.3"),
                author="alice",
                timestamp=datetime(2020, 1, 1, 12, 0, 0),
                branch="MAIN",
                log_message="r3",
            ),
        ]
        reviews = [
            Review(
                review_id="R-1",
                revision_tuples=(RevisionTuple(path="src/foo.c", revision="1.1"),),
                submitted_at=datetime(2020, 1, 1, 10, 30, 0),
                summary="review 1",
            ),
            Review(
                review_id="R-2",
                revision_tuples=(RevisionTuple(path="src/foo.c", revision="1.3"),),
                submitted_at=datetime(2020, 1, 1, 12, 30, 0),
                summary="review 2",
            ),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = resolve_commit_groups(
                revisions,
                reviews,
                store,
                AuditThresholds(time_window_minutes=30, max_files_per_commit=10, max_revisions_per_commit=10),
                HeuristicConfig(),
            )

        self.assertEqual(len(audit), 0)
        self.assertEqual(len(groups), 2)
        first_group = next(group for group in groups if group.commit_id == "review:R-1")
        second_group = next(group for group in groups if group.commit_id == "review:R-2")
        self.assertEqual([t.revision for t in first_group.revision_tuples], ["1.1", "1.2"])
        self.assertEqual([t.revision for t in second_group.revision_tuples], ["1.3"])

    def test_missing_review_metadata_emits_audit(self) -> None:
        reviews = [
            Review(
                review_id="R-missing",
                revision_tuples=(RevisionTuple(path="src/missing.c", revision="1.1"),),
                submitted_at=None,
                summary=None,
            )
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = resolve_commit_groups(
                [],
                reviews,
                store,
                AuditThresholds(time_window_minutes=30, max_files_per_commit=1, max_revisions_per_commit=1),
                HeuristicConfig(),
            )

        self.assertEqual(len(groups), 0)
        self.assertEqual(len(audit), 1)
        self.assertEqual(audit[0].key, "missing_metadata")


if __name__ == "__main__":
    unittest.main()
