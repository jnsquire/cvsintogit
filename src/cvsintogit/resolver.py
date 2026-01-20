from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .audit import AuditIssue
from .config import AuditThresholds, HeuristicConfig
from .models import CommitGroup, RcsRevision, Review, RevisionTuple
from .normalization import normalize_tuple_set
from .overrides_db import OverridesStore
from .review_resolver import latest_review_wins


def resolve_commit_groups(
    revisions: Iterable[RcsRevision],
    reviews: Iterable[Review],
    overrides: OverridesStore,
    thresholds: AuditThresholds,
    heuristics: HeuristicConfig,
) -> Tuple[List[CommitGroup], List[AuditIssue]]:
    """Resolve commit groups using overrides > reviews > heuristics."""

    revisions_by_tuple: Dict[RevisionTuple, RcsRevision] = {r.tuple: r for r in revisions}
    revisions_by_path = _index_revisions_by_path(revisions_by_tuple.values())

    review_groups: List[CommitGroup] = []
    audit: List[AuditIssue] = []

    # Latest review wins, then sort by submitted_at (fallback to revision timestamps).
    deduped_reviews = latest_review_wins(reviews)
    sorted_reviews = sorted(
        deduped_reviews,
        key=lambda r: r.submitted_at or _latest_revision_time(r, revisions_by_tuple),
    )

    for review in sorted_reviews:
        tuple_set = _expand_review_tuple_set(
            review,
            sorted_reviews,
            revisions_by_tuple,
            revisions_by_path,
        )
        override = overrides.get_commit_override(tuple_set)

        author, timestamp, message, branch = _resolve_from_override_or_review(
            review, tuple_set, revisions_by_tuple, override
        )

        if not author or not timestamp:
            audit.append(AuditIssue("missing_metadata", f"Review {review.review_id} missing metadata"))
            continue

        commit_id = f"review:{review.review_id}"
        review_groups.append(
            CommitGroup(
                commit_id=commit_id,
                revision_tuples=tuple_set,
                author=author,
                timestamp=timestamp,
                message=message,
                branch=branch,
            )
        )

    # Heuristic recovery: group remaining revisions by time windows/author.
    unresolved = _uncovered_revisions(revisions_by_tuple, review_groups)
    if unresolved:
        recovered, issues = _heuristic_group(unresolved, thresholds, heuristics)
        review_groups.extend(recovered)
        audit.extend(issues)

    return review_groups, audit


def _resolve_from_override_or_review(
    review: Review,
    tuple_set: Tuple[RevisionTuple, ...],
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
    override,
) -> Tuple[Optional[str], Optional[datetime], str, Optional[str]]:
    if override:
        author = override.author or _dominant_author(tuple_set, revisions_by_tuple)
        timestamp = _parse_iso(override.timestamp_iso) or _latest_revision_time_tuple(tuple_set, revisions_by_tuple)
        message = override.message or _message_from_revisions(tuple_set, revisions_by_tuple, review)
        return author, timestamp, message, override.branch

    author = _dominant_author(tuple_set, revisions_by_tuple)
    timestamp = review.submitted_at or _latest_revision_time_tuple(tuple_set, revisions_by_tuple)
    message = _message_from_revisions(tuple_set, revisions_by_tuple, review)
    return author, timestamp, message, None


def _message_from_revisions(
    tuple_set: Tuple[RevisionTuple, ...],
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
    review: Review,
) -> str:
    # Prefer rlog message if any, otherwise review summary.
    for item in tuple_set:
        rev = revisions_by_tuple.get(item)
        if rev and rev.log_message:
            return rev.log_message
    return review.summary or f"Review {review.review_id}"


def _dominant_author(
    tuple_set: Tuple[RevisionTuple, ...],
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
) -> Optional[str]:
    counts: Dict[str, int] = {}
    for item in tuple_set:
        rev = revisions_by_tuple.get(item)
        if rev:
            counts[rev.author] = counts.get(rev.author, 0) + 1
    if not counts:
        return None
    return max(counts.items(), key=lambda kv: kv[1])[0]


def _latest_revision_time(review: Review, revisions_by_tuple: Dict[RevisionTuple, RcsRevision]) -> datetime:
    return _latest_revision_time_tuple(review.revision_tuples, revisions_by_tuple)


def _latest_revision_time_tuple(
    tuple_set: Sequence[RevisionTuple],
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
) -> datetime:
    times = [revisions_by_tuple[t].timestamp for t in tuple_set if t in revisions_by_tuple]
    if not times:
        return datetime.min
    return max(times)


def _uncovered_revisions(
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
    commit_groups: Sequence[CommitGroup],
) -> List[RcsRevision]:
    covered = set()
    for group in commit_groups:
        covered.update(group.revision_tuples)
    return [r for t, r in revisions_by_tuple.items() if t not in covered]


def _heuristic_group(
    revisions: Sequence[RcsRevision],
    thresholds: AuditThresholds,
    heuristics: HeuristicConfig,
) -> Tuple[List[CommitGroup], List[AuditIssue]]:
    if not revisions:
        return [], []

    revisions_sorted = sorted(revisions, key=lambda r: r.timestamp)
    groups: List[CommitGroup] = []
    audit: List[AuditIssue] = []

    window = timedelta(minutes=thresholds.time_window_minutes)
    current: List[RcsRevision] = []
    current_start = revisions_sorted[0].timestamp

    def flush_current() -> None:
        if not current:
            return
        tuple_set = normalize_tuple_set([r.tuple for r in current])
        author = _dominant_author(tuple_set, {r.tuple: r for r in current})
        timestamp = current[-1].timestamp
        message = current[-1].log_message or "Heuristic commit"
        groups.append(
            CommitGroup(
                commit_id=f"heuristic:{timestamp.isoformat()}",
                revision_tuples=tuple_set,
                author=author or "unknown",
                timestamp=timestamp,
                message=message,
                branch=current[-1].branch if heuristics.allow_cross_branch_unification else None,
            )
        )
        if len(tuple_set) > thresholds.max_revisions_per_commit:
            audit.append(AuditIssue("large_commit", f"Heuristic commit with {len(tuple_set)} revisions"))
        if len({r.tuple.path for r in current}) > thresholds.max_files_per_commit:
            audit.append(AuditIssue("large_commit_files", "Heuristic commit exceeds file threshold"))

    for rev in revisions_sorted:
        if (rev.timestamp - current_start) > window or (current and rev.author != current[-1].author):
            flush_current()
            current = []
            current_start = rev.timestamp
        current.append(rev)

    flush_current()
    return groups, audit


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    return datetime.fromisoformat(value)


def _index_revisions_by_path(revisions: Iterable[RcsRevision]) -> Dict[str, List[RcsRevision]]:
    by_path: Dict[str, List[RcsRevision]] = {}
    for rev in revisions:
        by_path.setdefault(rev.tuple.path, []).append(rev)
    for path in by_path:
        by_path[path].sort(key=lambda r: r.timestamp)
    return by_path


def _expand_review_tuple_set(
    review: Review,
    all_reviews: Sequence[Review],
    revisions_by_tuple: Dict[RevisionTuple, RcsRevision],
    revisions_by_path: Dict[str, List[RcsRevision]],
) -> Tuple[RevisionTuple, ...]:
    base_set = normalize_tuple_set(review.revision_tuples)

    review_times_by_path: Dict[str, List[datetime]] = {}
    for item in all_reviews:
        for tuple_item in normalize_tuple_set(item.revision_tuples):
            rev = revisions_by_tuple.get(tuple_item)
            if rev:
                review_times_by_path.setdefault(tuple_item.path, []).append(rev.timestamp)
    for path in review_times_by_path:
        review_times_by_path[path].sort()

    reviewed_time_by_path: Dict[str, datetime] = {}
    for tuple_item in base_set:
        rev = revisions_by_tuple.get(tuple_item)
        if not rev:
            continue
        current = reviewed_time_by_path.get(tuple_item.path)
        reviewed_time_by_path[tuple_item.path] = rev.timestamp if current is None else max(current, rev.timestamp)

    expanded: List[RevisionTuple] = list(base_set)
    for path, reviewed_time in reviewed_time_by_path.items():
        cutoff: Optional[datetime] = None
        for ts in review_times_by_path.get(path, []):
            if ts > reviewed_time:
                cutoff = ts
                break
        for rev in revisions_by_path.get(path, []):
            if rev.timestamp <= reviewed_time:
                continue
            if cutoff and rev.timestamp >= cutoff:
                break
            expanded.append(rev.tuple)

    return normalize_tuple_set(expanded)
