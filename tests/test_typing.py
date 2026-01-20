from __future__ import annotations

import unittest
from typing import get_args, get_origin

from cvsintogit.models import RevisionTuple
from cvsintogit.typing import RevisionTupleSet


class TypingAliasTests(unittest.TestCase):
    def test_revision_tuple_set_alias(self) -> None:
        origin = get_origin(RevisionTupleSet)
        args = get_args(RevisionTupleSet)
        self.assertIsNotNone(origin)
        self.assertEqual(args, (RevisionTuple,))


if __name__ == "__main__":
    unittest.main()
