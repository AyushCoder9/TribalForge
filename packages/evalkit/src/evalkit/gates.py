"""Regression gate thresholds. CI fails when current metrics violate these.

Gates are split:
- absolute_min  -> metric must be >= threshold
- absolute_max  -> metric must be <= threshold
- regression_drop -> if baseline supplied, drop > N from baseline -> fail
"""

from __future__ import annotations

from dataclasses import dataclass, field

from shared.schemas import EvalMetrics


@dataclass(frozen=True)
class Gate:
    metric: str
    absolute_min: float | None = None
    absolute_max: float | None = None
    max_regression_drop: float | None = None  # only used when baseline given


GATES: tuple[Gate, ...] = (
    Gate("retrieval_recall_at_5", absolute_min=0.85, max_regression_drop=0.03),
    Gate("citation_precision", absolute_min=0.80, max_regression_drop=0.03),
    Gate("diagnosis_accuracy", absolute_min=0.75, max_regression_drop=0.05),
    Gate("hallucination_rate", absolute_max=0.05, max_regression_drop=0.02),
    Gate("p95_latency_ms", absolute_max=8000.0, max_regression_drop=2000.0),
    Gate("mean_cost_usd", absolute_max=0.04, max_regression_drop=0.01),
)


@dataclass
class GateResult:
    passed: bool
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _metric(m: EvalMetrics, name: str) -> float:
    return float(getattr(m, name))


def check_gates(
    current: EvalMetrics,
    baseline: EvalMetrics | None = None,
) -> GateResult:
    result = GateResult(passed=True)

    for g in GATES:
        cur = _metric(current, g.metric)

        if g.absolute_min is not None and cur < g.absolute_min:
            result.failures.append(
                f"{g.metric}: {cur:.4f} below floor {g.absolute_min:.4f}"
            )
        if g.absolute_max is not None and cur > g.absolute_max:
            result.failures.append(
                f"{g.metric}: {cur:.4f} above ceiling {g.absolute_max:.4f}"
            )

        if baseline is not None and g.max_regression_drop is not None:
            base = _metric(baseline, g.metric)
            # For "higher is better" metrics, regression = base - cur > drop.
            # For "lower is better" (max-bounded), regression = cur - base > drop.
            higher_is_better = g.absolute_min is not None
            delta = round((base - cur) if higher_is_better else (cur - base), 6)
            if delta > round(g.max_regression_drop, 6):
                msg = (
                    f"{g.metric}: regression {delta:+.4f} exceeds drop budget "
                    f"{g.max_regression_drop:.4f} (baseline={base:.4f}, current={cur:.4f})"
                )
                result.failures.append(msg)

    result.passed = not result.failures
    return result
