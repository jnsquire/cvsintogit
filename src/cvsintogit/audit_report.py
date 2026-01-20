from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

from .audit import AuditIssue


def write_audit_json(path: Path, issues: Iterable[AuditIssue]) -> None:
    data = [{"key": issue.key, "message": issue.message} for issue in issues]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def write_audit_csv(path: Path, issues: Iterable[AuditIssue]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["key", "message"])
        writer.writeheader()
        for issue in issues:
            writer.writerow({"key": issue.key, "message": issue.message})
