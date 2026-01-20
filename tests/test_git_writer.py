from __future__ import annotations

import tempfile
import unittest
from typing import cast
from datetime import datetime
from pathlib import Path

from git import Repo
from git.objects.tree import Tree

from cvsintogit.git_writer import write_git_history
from cvsintogit.models import CommitGroup, RcsRevision, RevisionTuple


class GitWriterTests(unittest.TestCase):
    def test_content_provider_writes_and_updates(self) -> None:
        tuple_a = RevisionTuple(path="src/foo.txt", revision="1.1")
        tuple_b = RevisionTuple(path="src/foo.txt", revision="1.2")

        revisions = {
            tuple_a: RcsRevision(
                tuple=tuple_a,
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                branch=None,
                log_message=None,
            ),
            tuple_b: RcsRevision(
                tuple=tuple_b,
                author="alice",
                timestamp=datetime(2020, 1, 1, 11, 0, 0),
                branch=None,
                log_message=None,
            ),
        }

        commit_groups = [
            CommitGroup(
                commit_id="c1",
                revision_tuples=(tuple_a,),
                author="alice",
                timestamp=datetime(2020, 1, 1, 10, 0, 0),
                message="first",
            ),
            CommitGroup(
                commit_id="c2",
                revision_tuples=(tuple_b,),
                author="alice",
                timestamp=datetime(2020, 1, 1, 11, 0, 0),
                message="second",
                parents=("c1",),
            ),
        ]

        content_map = {
            tuple_a: "hello",
            tuple_b: "hello world",
        }

        def provider(revision_tuple: RevisionTuple):
            return content_map[revision_tuple]

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            write_git_history(repo_path, commit_groups, revisions, provider)

            repo = Repo(repo_path)
            try:
                commits = list(repo.iter_commits())
                self.assertEqual(len(commits), 2)
                latest = commits[0]
                self.assertEqual(len(latest.parents), 1)

                src_tree = cast(Tree, latest.tree["src"])
                blob = src_tree["foo.txt"]
                self.assertEqual(blob.data_stream.read().decode("utf-8"), "hello world")
            finally:
                repo.close()

    def test_content_provider_deletes_files(self) -> None:
        tuple_a = RevisionTuple(path="src/remove.txt", revision="1.1")
        tuple_b = RevisionTuple(path="src/remove.txt", revision="1.2")

        revisions = {
            tuple_a: RcsRevision(
                tuple=tuple_a,
                author="bob",
                timestamp=datetime(2020, 1, 2, 9, 0, 0),
                branch=None,
                log_message=None,
            ),
            tuple_b: RcsRevision(
                tuple=tuple_b,
                author="bob",
                timestamp=datetime(2020, 1, 2, 10, 0, 0),
                branch=None,
                log_message=None,
            ),
        }

        commit_groups = [
            CommitGroup(
                commit_id="c1",
                revision_tuples=(tuple_a,),
                author="bob",
                timestamp=datetime(2020, 1, 2, 9, 0, 0),
                message="add",
            ),
            CommitGroup(
                commit_id="c2",
                revision_tuples=(tuple_b,),
                author="bob",
                timestamp=datetime(2020, 1, 2, 10, 0, 0),
                message="remove",
                parents=("c1",),
            ),
        ]

        content_map = {
            tuple_a: "temp",
            tuple_b: None,
        }

        def provider(revision_tuple: RevisionTuple):
            return content_map[revision_tuple]

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            write_git_history(repo_path, commit_groups, revisions, provider)

            repo = Repo(repo_path)
            try:
                latest = next(repo.iter_commits())
                with self.assertRaises(KeyError):
                    _ = latest.tree / "src" / "remove.txt"
            finally:
                repo.close()

    def test_no_content_provider_stages_working_tree(self) -> None:
        commit_groups = [
            CommitGroup(
                commit_id="c1",
                revision_tuples=(),
                author="carol",
                timestamp=datetime(2020, 1, 3, 8, 0, 0),
                message="bootstrap",
            )
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            (repo_path / "README.md").write_text("hello", encoding="utf-8")
            write_git_history(repo_path, commit_groups, {}, None)

            repo = Repo(repo_path)
            try:
                latest = next(repo.iter_commits())
                self.assertEqual(latest.message.strip(), "bootstrap")
            finally:
                repo.close()

    def test_bytes_content_and_existing_repo_head(self) -> None:
        tuple_a = RevisionTuple(path="src/data.bin", revision="1.1")
        tuple_b = RevisionTuple(path="src/data.bin", revision="1.2")

        revisions = {
            tuple_a: RcsRevision(
                tuple=tuple_a,
                author="dana",
                timestamp=datetime(2020, 1, 4, 9, 0, 0),
                branch=None,
                log_message=None,
            ),
            tuple_b: RcsRevision(
                tuple=tuple_b,
                author="dana",
                timestamp=datetime(2020, 1, 4, 10, 0, 0),
                branch=None,
                log_message=None,
            ),
        }

        commit_groups_first = [
            CommitGroup(
                commit_id="c1",
                revision_tuples=(tuple_a,),
                author="dana",
                timestamp=datetime(2020, 1, 4, 9, 0, 0),
                message="first",
            )
        ]

        commit_groups_second = [
            CommitGroup(
                commit_id="c2",
                revision_tuples=(tuple_b,),
                author="dana",
                timestamp=datetime(2020, 1, 4, 10, 0, 0),
                message="second",
            )
        ]

        content_map = {tuple_a: b"\x00\x01", tuple_b: b"\x02\x03"}

        def provider(revision_tuple: RevisionTuple):
            return content_map[revision_tuple]

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            write_git_history(repo_path, commit_groups_first, revisions, provider)
            write_git_history(repo_path, commit_groups_second, revisions, provider)

            repo = Repo(repo_path)
            try:
                commits = list(repo.iter_commits())
                self.assertEqual(len(commits), 2)
                src_tree = cast(Tree, commits[0].tree["src"])
                blob = src_tree["data.bin"]
                self.assertEqual(blob.data_stream.read(), b"\x02\x03")
            finally:
                repo.close()


if __name__ == "__main__":
    unittest.main()
