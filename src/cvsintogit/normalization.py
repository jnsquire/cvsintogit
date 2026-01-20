from __future__ import annotations

from typing import Iterable, Tuple

from .config import PathNormalizationConfig
from .models import RevisionTuple
from .path_utils import normalize_path


def normalize_revision_tuple(
    item: RevisionTuple,
    config: PathNormalizationConfig | None = None,
) -> RevisionTuple:
    config = config or PathNormalizationConfig()
    return RevisionTuple(
        path=normalize_path(item.path, case_sensitive=config.case_sensitive),
        revision=item.revision,
    )


def normalize_tuple_set(
    items: Iterable[RevisionTuple],
    config: PathNormalizationConfig | None = None,
) -> Tuple[RevisionTuple, ...]:
    normalized = [normalize_revision_tuple(i, config) for i in items]
    return tuple(sorted(normalized, key=lambda t: (t.path, t.revision)))
