from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable, Optional

from git import Actor, Repo

from .models import CommitGroup, RcsRevision, RevisionTuple

ContentProvider = Callable[[RevisionTuple], Optional[bytes | str]]


def write_git_history(
    repo_path: Path,
    commit_groups: Iterable[CommitGroup],
    revision_lookup: dict[RevisionTuple, RcsRevision],
    content_provider: ContentProvider | None = None,
    default_branch: str = "main",
) -> None:
    """Write commits using GitPython."""

    repo = Repo.init(repo_path)
    try:
        if repo.head.is_valid():
            repo.git.checkout(default_branch)
        else:
            repo.git.checkout("-b", default_branch)

        commit_map = {}
        for group in commit_groups:
            _apply_revision_changes(repo, group, revision_lookup, content_provider)
            author = Actor(group.author, f"{group.author}@example.com")
            parent_commits = [commit_map[p] for p in group.parents if p in commit_map] or None
            commit = repo.index.commit(
                group.message,
                author=author,
                committer=author,
                author_date=group.timestamp.isoformat(),
                commit_date=group.timestamp.isoformat(),
                parent_commits=parent_commits,
            )
            commit_map[group.commit_id] = commit
    finally:
        repo.close()


def _apply_revision_changes(
    repo: Repo,
    group: CommitGroup,
    revision_lookup: dict[RevisionTuple, RcsRevision],
    content_provider: ContentProvider | None,
) -> None:
    """Apply file changes for revisions using a content provider.

    When no content provider is supplied, stages the entire working tree.
    """

    if content_provider is None:
        repo.index.add(["."])
        return

    added: list[str] = []
    removed: list[str] = []
    working_root = Path(repo.working_tree_dir or ".")

    for revision_tuple in group.revision_tuples:
        content = content_provider(revision_tuple)
        file_path = working_root / revision_tuple.path
        if content is None:
            if file_path.exists():
                file_path.unlink()
            removed.append(revision_tuple.path)
            continue

        file_path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            file_path.write_bytes(content)
        else:
            file_path.write_text(content, encoding="utf-8")
        added.append(revision_tuple.path)

    if added:
        repo.index.add(added)
    if removed:
        try:
            repo.index.remove(removed, working_tree=True)
        except Exception:
            repo.git.rm("--ignore-unmatch", *removed)
