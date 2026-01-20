from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cvsintogit.audit import AuditIssue
from cvsintogit.audit_report import write_audit_csv, write_audit_json


class AuditReportTests(unittest.TestCase):
    def test_write_audit_json(self) -> None:
        issues = [
            AuditIssue(key="missing_metadata", message="Review R-1 missing metadata"),
            AuditIssue(key="large_commit", message="Too many revisions"),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "audit.json"
            write_audit_json(path, issues)
            payload = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(len(payload), 2)
        self.assertEqual(payload[0]["key"], "missing_metadata")

    def test_write_audit_csv(self) -> None:
        issues = [
            AuditIssue(key="large_commit", message="Too many revisions"),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "audit.csv"
            write_audit_csv(path, issues)
            content = path.read_text(encoding="utf-8")

        self.assertIn("key,message", content)
        self.assertIn("large_commit", content)


if __name__ == "__main__":
    unittest.main()
