# Plugin API (push ingestion)

Use the `PushIngestor` to feed data from your own CVS container objects and review containers.

The ingestion API is intentionally lightweight: you provide objects that *look* like the protocols, and the ingestor normalizes paths and timestamps while collecting revisions and reviews for later processing.

## Required container shape
Your objects only need to match these attributes:

- `CvsFileProtocol`: `path: str`, `revisions: Iterable[CvsRevisionProtocol]`
- `CvsRevisionProtocol`: `revision: str`, `author: str`, `timestamp: datetime | str`, `branch: Optional[str]`, `log_message: Optional[str]`
- `ReviewProtocol`: `review_id: str`, `revision_tuples: Iterable[ReviewTupleProtocol]`, `submitted_at: Optional[datetime]`, `summary: Optional[str]`
- `ReviewTupleProtocol`: `path: str`, `revision: str`

## Protocol definitions

The protocol types are defined in the library at [src/cvsintogit/protocols.py](src/cvsintogit/protocols.py) and exported from [src/cvsintogit/__init__.py](src/cvsintogit/__init__.py).

### Optional behavior notes
- `timestamp` can be a `datetime` or an ISO-8601 string (e.g., `"2020-01-01T12:34:56"`).
- Paths are normalized to POSIX-style separators (`\` -> `/`) and leading `./` is stripped.
- If `PathNormalizationConfig.case_sensitive` is `False`, paths are case-folded.

## Configuration

`PushIngestor` accepts a `PathNormalizationConfig` so that tuple-set hashing and review matching are stable across platforms.

```python
from cvsintogit.config import PathNormalizationConfig
from cvsintogit.ingest import PushIngestor

collector = PushIngestor(
    path_config=PathNormalizationConfig(case_sensitive=False)
)
```

## Review precedence and grouping

Review-based grouping uses a “latest review wins” rule for identical tuple-sets. When a review includes a file revision, the resolver will also include **successive revisions of the same file** up to (but not including) the next review for that file. This helps fold follow-on revisions into the same review-backed commit.

## Example usage

## Example usage

```python
from cvsintogit.ingest import PushIngestor

collector = PushIngestor()
for cvs_file in cvs_files:
    collector.push_file(cvs_file)

for review in reviews:
    collector.push_review(review)

revisions = collector.get_revisions()
reviews = collector.get_reviews()
```

## Running the pipeline

```python
from pathlib import Path
from cvsintogit.config import AuditThresholds, HeuristicConfig
from cvsintogit.overrides_db import OverridesStore
from cvsintogit.pipeline import run_pipeline

store = OverridesStore(Path("overrides.db"))
groups, audit = run_pipeline(
    revisions,
    reviews,
    store,
    thresholds=AuditThresholds(),
    heuristics=HeuristicConfig(),
)
```

## Overrides and thresholds

You can pin commit metadata (author/message/timestamp/branch) with tuple-set overrides and adjust heuristic thresholds.

```python
from cvsintogit.models import RevisionTuple

tuple_set = [RevisionTuple(path="src/foo.c", revision="1.1")]
store.set_commit_override(tuple_set, author="alice", message="override message")
store.set_threshold("time_window_minutes", "45")
```

## Git emission (optional)

To write commits, provide a content provider that returns the file contents for each `RevisionTuple`. Return `None` to delete the file at that revision.

```python
from cvsintogit.git_writer import write_git_history

def content_provider(revision_tuple):
    return content_map.get(revision_tuple)  # str | bytes | None

write_git_history(Path("repo"), groups, {r.tuple: r for r in revisions}, content_provider)
```
