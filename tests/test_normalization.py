from __future__ import annotations

import unittest

from cvsintogit.config import PathNormalizationConfig
from cvsintogit.normalization import normalize_revision_tuple
from cvsintogit.models import RevisionTuple


class NormalizationTests(unittest.TestCase):
    def test_case_insensitive_normalization(self) -> None:
        config = PathNormalizationConfig(case_sensitive=False)
        result = normalize_revision_tuple(
            RevisionTuple(path="Src\\FOO.c", revision="1.1"),
            config,
        )
        self.assertEqual(result.path, "src/foo.c")


if __name__ == "__main__":
    unittest.main()
