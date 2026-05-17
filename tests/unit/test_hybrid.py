from __future__ import annotations

from apps.api.rag.hybrid import rrf_fuse


def test_rrf_prefers_items_in_both_lists() -> None:
    bm25 = [("a", 0.9), ("b", 0.5), ("c", 0.3)]
    dense = [("c", 0.95), ("a", 0.6), ("d", 0.2)]
    fused = rrf_fuse(bm25, dense, key=lambda x: x)
    keys = [f.item for f in fused]
    # 'a' and 'c' appear in both, should rank above 'b' and 'd'.
    assert keys.index("a") < keys.index("b")
    assert keys.index("c") < keys.index("d")


def test_rrf_handles_empty_lists() -> None:
    fused = rrf_fuse([], [("x", 1.0)], key=lambda x: x)
    assert [f.item for f in fused] == ["x"]
    assert fused[0].score > 0
