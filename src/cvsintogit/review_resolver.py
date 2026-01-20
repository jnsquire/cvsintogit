from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from .models import Review, RevisionTuple
from .normalization import normalize_tuple_set


def latest_review_wins(reviews: Iterable[Review]) -> List[Review]:
    """Collapse reviews so latest review for a tuple-set wins."""
    grouped: Dict[Tuple[RevisionTuple, ...], Review] = {}
    for review in reviews:
        key = normalize_tuple_set(review.revision_tuples)
        existing = grouped.get(key)
        if not existing or (review.submitted_at and existing.submitted_at and review.submitted_at > existing.submitted_at):
            grouped[key] = review
    return list(grouped.values())
