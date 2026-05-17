from __future__ import annotations

from shared.schemas import EvalMetrics

from evalkit.gates import check_gates


def _metrics(**overrides) -> EvalMetrics:
    base = dict(
        retrieval_recall_at_5=0.90,
        citation_precision=0.85,
        diagnosis_accuracy=0.80,
        hallucination_rate=0.02,
        p50_latency_ms=2000,
        p95_latency_ms=5000,
        p99_latency_ms=7000,
        mean_cost_usd=0.02,
        n_cases=20,
        n_passed=18,
    )
    base.update(overrides)
    return EvalMetrics(**base)


def test_gates_pass_on_good_metrics() -> None:
    res = check_gates(_metrics())
    assert res.passed, res.failures


def test_gates_fail_when_recall_below_floor() -> None:
    res = check_gates(_metrics(retrieval_recall_at_5=0.50))
    assert not res.passed
    assert any("retrieval_recall_at_5" in f for f in res.failures)


def test_gates_fail_when_latency_above_ceiling() -> None:
    res = check_gates(_metrics(p95_latency_ms=10000))
    assert not res.passed
    assert any("p95_latency_ms" in f for f in res.failures)


def test_gates_detect_regression_against_baseline() -> None:
    cur = _metrics(diagnosis_accuracy=0.65)
    base = _metrics(diagnosis_accuracy=0.80)
    res = check_gates(cur, baseline=base)
    assert not res.passed
    assert any("diagnosis_accuracy" in f for f in res.failures)


def test_gates_pass_within_drop_budget() -> None:
    cur = _metrics(citation_precision=0.82)
    base = _metrics(citation_precision=0.85)
    # 0.03 drop allowed for citation_precision (it sits exactly at budget edge).
    res = check_gates(cur, baseline=base)
    assert res.passed, res.failures
