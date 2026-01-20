from __future__ import annotations

import hashlib
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from .models import RevisionTuple, TupleSet
from .normalization import normalize_tuple_set


@dataclass(frozen=True)
class CommitOverride:
    """Commit-level override keyed by a tuple set hash."""

    tuple_hash: str
    author: Optional[str]
    message: Optional[str]
    timestamp_iso: Optional[str]
    branch: Optional[str]


class OverridesStore:
    """SQLite-backed overrides and thresholds store."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _ensure_schema(self) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS commit_overrides (
                    tuple_hash TEXT PRIMARY KEY,
                    author TEXT,
                    message TEXT,
                    timestamp_iso TEXT,
                    branch TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS thresholds (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def tuple_set_hash(tuple_set: TupleSet) -> str:
        """Stable hash key for a normalized tuple set."""
        joined = "|".join(f"{t.path}:{t.revision}" for t in tuple_set)
        return hashlib.sha256(joined.encode("utf-8")).hexdigest()

    def set_commit_override(
        self,
        tuple_set: Sequence[RevisionTuple],
        author: Optional[str] = None,
        message: Optional[str] = None,
        timestamp_iso: Optional[str] = None,
        branch: Optional[str] = None,
    ) -> str:
        self._validate_tuple_set(tuple_set)
        self._validate_timestamp(timestamp_iso)
        normalized = normalize_tuple_set(tuple_set)
        tuple_hash = self.tuple_set_hash(normalized)
        with closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO commit_overrides (tuple_hash, author, message, timestamp_iso, branch)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(tuple_hash) DO UPDATE SET
                    author=excluded.author,
                    message=excluded.message,
                    timestamp_iso=excluded.timestamp_iso,
                    branch=excluded.branch
                """,
                (tuple_hash, author, message, timestamp_iso, branch),
            )
            conn.commit()
        return tuple_hash

    def get_commit_override(self, tuple_set: Sequence[RevisionTuple]) -> Optional[CommitOverride]:
        self._validate_tuple_set(tuple_set)
        normalized = normalize_tuple_set(tuple_set)
        tuple_hash = self.tuple_set_hash(normalized)
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT tuple_hash, author, message, timestamp_iso, branch FROM commit_overrides WHERE tuple_hash = ?",
                (tuple_hash,),
            ).fetchone()
        if not row:
            return None
        return CommitOverride(*row)

    def delete_commit_override(self, tuple_set: Sequence[RevisionTuple]) -> None:
        self._validate_tuple_set(tuple_set)
        normalized = normalize_tuple_set(tuple_set)
        tuple_hash = self.tuple_set_hash(normalized)
        with closing(self._connect()) as conn:
            conn.execute("DELETE FROM commit_overrides WHERE tuple_hash = ?", (tuple_hash,))
            conn.commit()

    def set_threshold(self, key: str, value: str) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO thresholds (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value
                """,
                (key, value),
            )
            conn.commit()

    def get_threshold(self, key: str) -> Optional[str]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT value FROM thresholds WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    @staticmethod
    def _validate_tuple_set(tuple_set: Sequence[RevisionTuple]) -> None:
        if not tuple_set:
            raise ValueError("tuple_set must not be empty")

    @staticmethod
    def _validate_timestamp(timestamp_iso: Optional[str]) -> None:
        if timestamp_iso is None:
            return
        try:
            datetime.fromisoformat(timestamp_iso)
        except ValueError as exc:
            raise ValueError("timestamp_iso must be ISO-8601 parseable") from exc
