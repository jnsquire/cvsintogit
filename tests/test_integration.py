from __future__ import annotations

import tempfile
import unittest
from typing import cast
from pathlib import Path

from git import Repo

from cvsintogit.git_writer import write_git_history
from cvsintogit.ingest import PushIngestor
from cvsintogit.overrides_db import OverridesStore
from cvsintogit.pipeline import run_pipeline
from cvsintogit.protocols import CvsFileProtocol, ReviewProtocol
from tests.fixtures import FakeCvsFile, FakeCvsRevision, FakeReview, FakeReviewTuple


class IntegrationPipelineTests(unittest.TestCase):
    def test_pipeline_to_git(self) -> None:
        ingestor = PushIngestor()
        revision = FakeCvsRevision(
            revision="1.1",
            author="alice",
            timestamp="2020-01-01T10:00:00",
            branch="MAIN",
            log_message="init",
        )
        ingestor.push_file(cast(CvsFileProtocol, FakeCvsFile(path="src\\hello.txt", revisions=[revision])))
        ingestor.push_review(
            cast(
                ReviewProtocol,
                FakeReview(
                review_id="R-1",
                revision_tuples=[FakeReviewTuple(path="src\\hello.txt", revision="1.1")],
                summary="review summary",
                ),
            )
        )

        revisions = ingestor.get_revisions()
        reviews = ingestor.get_reviews()

        with tempfile.TemporaryDirectory() as tmpdir:
            store = OverridesStore(Path(tmpdir) / "overrides.db")
            groups, audit = run_pipeline(revisions, reviews, store, None, None)
            self.assertEqual(len(audit), 0)
            self.assertEqual(len(groups), 1)

            revision_lookup = {r.tuple: r for r in revisions}
            content_map = {revisions[0].tuple: "hello"}

            def provider(revision_tuple):
                return content_map[revision_tuple]

            repo_path = Path(tmpdir) / "repo"
            write_git_history(repo_path, groups, revision_lookup, provider)

            repo = Repo(repo_path)
            try:
                commit = next(repo.iter_commits())
                self.assertEqual(commit.message.strip(), "init")
                blob = commit.tree / "src" / "hello.txt"
                self.assertEqual(blob.data_stream.read().decode("utf-8"), "hello")
            finally:
                repo.close()


if __name__ == "__main__":
    unittest.main()
