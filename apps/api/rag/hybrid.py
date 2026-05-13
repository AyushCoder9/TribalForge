"""Reciprocal Rank Fusion for combining BM25 + dense candidate lists.

Why RRF over weighted-sum: zero hyperparameters, robust to score scale drift
between BM25 (ts_rank_cd) and pgvector cosine similarity, well-validated by
the IR community (Cormack et al., 2009).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class FusedItem(Generic[T]):
    item: T
    score: float
    bm25_rank: int | None
    dense_rank: int | None


def rrf_fuse(
    bm25: Iterable[tuple[T, float]],
    dense: Iterable[tuple[T, float]],
    *,
    key: Callable[[T], object] = id,
    k: int = 60,
) -> list[FusedItem[T]]:
    """Combine two ranked lists via Reciprocal Rank Fusion.

    rrf_score(item) = sum(1 / (k + rank_in_list)) over all lists containing item.
    Returns items sorted by descending RRF score.
    """
    bm25_list = list(bm25)
    dense_list = list(dense)

    bm25_rank: dict[object, int] = {key(item): i + 1 for i, (item, _s) in enumerate(bm25_list)}
    dense_rank: dict[object, int] = {key(item): i + 1 for i, (item, _s) in enumerate(dense_list)}

    items_by_key: dict[object, T] = {}
    for item, _ in bm25_list:
        items_by_key[key(item)] = item
    for item, _ in dense_list:
        items_by_key.setdefault(key(item), item)

    fused: list[FusedItem[T]] = []
    for kk, item in items_by_key.items():
        score = 0.0
        br = bm25_rank.get(kk)
        dr = dense_rank.get(kk)
        if br is not None:
            score += 1.0 / (k + br)
        if dr is not None:
            score += 1.0 / (k + dr)
        fused.append(FusedItem(item=item, score=score, bm25_rank=br, dense_rank=dr))

    fused.sort(key=lambda f: -f.score)
    return fused
