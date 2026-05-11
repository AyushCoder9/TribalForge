from __future__ import annotations

from collections.abc import Sequence


def percentile(values: Sequence[float], p: float) -> float:
    """Linear-interpolation percentile, 0 <= p <= 100."""
    if not values:
        return 0.0
    if not 0 <= p <= 100:
        raise ValueError("p must be 0..100")
    arr = sorted(values)
    if len(arr) == 1:
        return float(arr[0])
    k = (len(arr) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(arr) - 1)
    frac = k - lo
    return float(arr[lo] + (arr[hi] - arr[lo]) * frac)


def summarize_perf(latencies_ms: Sequence[float], costs_usd: Sequence[float]) -> dict[str, float]:
    return {
        "p50_latency_ms": percentile(latencies_ms, 50),
        "p95_latency_ms": percentile(latencies_ms, 95),
        "p99_latency_ms": percentile(latencies_ms, 99),
        "mean_cost_usd": (sum(costs_usd) / len(costs_usd)) if costs_usd else 0.0,
    }
