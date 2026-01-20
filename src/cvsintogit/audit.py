from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditIssue:
    key: str
    message: str
