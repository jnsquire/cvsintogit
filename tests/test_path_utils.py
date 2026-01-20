from __future__ import annotations

import unittest

from cvsintogit.path_utils import normalize_path


class PathUtilsTests(unittest.TestCase):
    def test_normalize_path_casefold(self) -> None:
        path = "Src\\Foo.C"
        normalized = normalize_path(path, case_sensitive=False)
        self.assertEqual(normalized, "src/foo.c")

    def test_normalize_path_strips_dot_segments(self) -> None:
        path = "./src/foo.c"
        normalized = normalize_path(path)
        self.assertEqual(normalized, "src/foo.c")


if __name__ == "__main__":
    unittest.main()
