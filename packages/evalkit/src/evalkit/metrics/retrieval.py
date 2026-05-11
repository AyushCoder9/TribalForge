from __future__ import annotations

from collections.abc import Iterable


def recall_at_k(
    retrieved_doc_ids: Iterable[str],
    expected_doc_ids: Iterable[str],
    k: int,
) -> float:
    """Fraction of expected_doc_ids that appear in the top-k retrieved.

    Returns 1.0 when expected_doc_ids is empty (no constraint).
    """
    expected = {d for d in expected_doc_ids if d}
    if not expected:
        return 1.0
    top = list(retrieved_doc_ids)[:k]
    hits = sum(1 for d in top if d in expected)
    return hits / len(expected)
