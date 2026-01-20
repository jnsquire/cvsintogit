# Implementation plan

## Goals
- Reconstruct Git history from CVS/RCS revisions with best-effort grouping.
- Precedence: overrides > review links > heuristics.
- Use GitPython for commit emission.
- Commit-level overrides keyed by tuple sets.
- Path normalization and “latest review wins.”
- Default audit thresholds are configurable via SQLite.

## Step-by-step plan

### 0. Plugin push ingestion API
1. Define protocol types for `CvsFile`/`CvsRevision` and `Review`/`ReviewTuple` containers.
2. Provide a push-based ingestion class (`PushIngestor`) that converts incoming objects to `RcsRevision` and `Review` entries.
3. Normalize paths during ingestion to keep tuple-set hashing stable.
4. Library-defined protocol types live in [src/cvsintogit/protocols.py](src/cvsintogit/protocols.py) and are re-exported from [src/cvsintogit/__init__.py](src/cvsintogit/__init__.py).

### 1. Define data model and normalization
1. Define `RevisionTuple` as `(path, revision)` and `RcsRevision` with author, timestamp, branch, and rlog message.
2. Normalize paths:
   - Convert `\\` to `/`.
   - Collapse `.`/`..` segments.
   - Strip leading `./`.
   - Ensure case normalization is optional and configurable.
3. Canonicalize tuple sets:
   - Normalize all paths.
   - Sort tuples by `(path, revision)`.
   - Build a stable hash for commit-level overrides.

### 2. SQLite schema and CRUD API
1. Create `commit_overrides` table keyed by `tuple_hash`.
2. Store fields: `author`, `message`, `timestamp_iso`, `branch`.
3. Create `thresholds` table keyed by string keys.
4. Implement CRUD functions for overrides and threshold getters/setters.
5. Add validation and integrity checks for empty tuple sets and invalid timestamps.

### 3. Review resolution
1. Parse reviews into `Review` objects containing tuple sets and optional metadata.
2. Apply “latest review wins” rule:
   - Sort by `submitted_at`, fallback to max revision timestamp.
   - If multiple reviews touch same tuple set, keep the newest.
3. For each review, build a `CommitGroup`:
   - `author`: override or dominant author from revisions.
   - `timestamp`: override or review `submitted_at` or latest revision time.
   - `message`: rlog message from any revision, else review summary.
   - `branch`: keep unified across branches.

### 4. Heuristic recovery
1. Group unresolved revisions by time windows (default 30 minutes).
2. Pick dominant author per group.
3. Use latest rlog message or a fallback message.
4. Emit audit issues when thresholds are exceeded.

### 5. Git emission
1. Initialize repo with GitPython.
2. For each `CommitGroup`, materialize file contents for all revisions.
3. Commit with author/committer from group and timestamps from metadata.
4. Emit audit report to JSON or CSV for manual review.

### 6. Configuration defaults
- `time_window_minutes`: 30
- `max_files_per_commit`: 200
- `max_revisions_per_commit`: 500

### 7. Testing
1. Unit tests for tuple normalization, hashing, and overrides.
2. Unit tests for review resolution ordering (“latest wins”).
3. Integration tests with synthetic RCS histories.
4. Golden tests for Git output shape.

## Checklist
- [x] Plugin push ingestion API (revisions + reviews).
- [x] Tuple normalization and stable tuple-set hashing.
- [x] SQLite overrides and thresholds CRUD.
- [x] Latest review wins resolution.
- [x] Heuristic recovery grouping and audit issues.
- [x] Audit report writers (JSON/CSV).
- [x] Unit tests for ingestion, overrides, review resolution, heuristics, and audit reports.
- [x] Path normalization options (case sensitivity config).
- [x] Override validation/integrity checks beyond tuple normalization.
- [x] Git emission: file materialization per revision and commit graph parents.
- [x] Integration tests with synthetic RCS histories.
- [ ] Golden tests for Git output shape.

## Deliverables
- `cvsintogit` Python package.
- `OverridesStore` CRUD API for overrides and thresholds.
- `resolve_commit_groups` pipeline.
- `write_git_history` GitPython emission.
- Audit reports for anomalies.
