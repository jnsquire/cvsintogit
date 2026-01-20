from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cvsintogit.models import RevisionTuple
from cvsintogit.normalization import normalize_tuple_set
from cvsintogit.overrides_db import OverridesStore


class OverrideHashTests(unittest.TestCase):
    def test_tuple_hash_is_stable(self) -> None:
        tuple_set = normalize_tuple_set(
            [
                RevisionTuple(path="src/foo.c", revision="1.1"),
                RevisionTuple(path="src/bar.c", revision="1.2"),
            ]
        )
        first = OverridesStore.tuple_set_hash(tuple_set)
        second = OverridesStore.tuple_set_hash(tuple_set)
        self.assertEqual(first, second)

    def test_tuple_hash_differs_for_different_sets(self) -> None:
        one = normalize_tuple_set(
            [
                RevisionTuple(path="src/foo.c", revision="1.1"),
            ]
        )
        two = normalize_tuple_set(
            [
                RevisionTuple(path="src/foo.c", revision="1.2"),
            ]
        )
        self.assertNotEqual(OverridesStore.tuple_set_hash(one), OverridesStore.tuple_set_hash(two))


class OverrideValidationTests(unittest.TestCase):
    def test_empty_tuple_set_rejected(self) -> None:
        with self.assertRaises(ValueError):
            OverridesStore(Path(":memory:")).set_commit_override([])

    def test_invalid_timestamp_rejected(self) -> None:
        with self.assertRaises(ValueError):
            OverridesStore(Path(":memory:")).set_commit_override(
                [RevisionTuple(path="src/foo.c", revision="1.1")],
                timestamp_iso="not-a-timestamp",
            )


class OverrideCrudTests(unittest.TestCase):
    def test_set_get_delete_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            tuple_set = [RevisionTuple(path="src/foo.c", revision="1.1")]
            store.set_commit_override(tuple_set, author="alice", message="msg")
            override = store.get_commit_override(tuple_set)
            self.assertIsNotNone(override)
            assert override is not None
            self.assertEqual(override.author, "alice")
            self.assertEqual(override.message, "msg")

            store.delete_commit_override(tuple_set)
            self.assertIsNone(store.get_commit_override(tuple_set))

    def test_threshold_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            store.set_threshold("time_window_minutes", "45")
            self.assertEqual(store.get_threshold("time_window_minutes"), "45")


if __name__ == "__main__":
    unittest.main()
