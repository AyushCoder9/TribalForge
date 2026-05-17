from __future__ import annotations

from evalkit.metrics.perf import percentile, summarize_perf
from evalkit.metrics.retrieval import recall_at_k


def test_recall_at_k_full_hit() -> None:
    assert recall_at_k(["a", "b", "c"], ["a"], k=5) == 1.0


def test_recall_at_k_partial() -> None:
    assert recall_at_k(["a", "b", "c"], ["a", "x"], k=3) == 0.5


def test_recall_at_k_outside_k() -> None:
    assert recall_at_k(["a", "b", "c"], ["d"], k=2) == 0.0


def test_recall_at_k_empty_expected_returns_one() -> None:
    # No constraint -> not penalized.
    assert recall_at_k(["a", "b"], [], k=2) == 1.0


def test_percentile_basic() -> None:
    values = [10, 20, 30, 40, 50]
    assert percentile(values, 50) == 30
    assert percentile(values, 100) == 50
    assert percentile(values, 0) == 10


def test_summarize_perf_keys() -> None:
    s = summarize_perf([100, 200, 300], [0.01, 0.02, 0.03])
    assert set(s) == {"p50_latency_ms", "p95_latency_ms", "p99_latency_ms", "mean_cost_usd"}
    assert s["mean_cost_usd"] == 0.02
