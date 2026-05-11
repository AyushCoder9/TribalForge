"""TribalForge eval harness — golden suite, metrics, CI gates."""

from evalkit.gates import GATES, GateResult, check_gates
from evalkit.golden import load_golden
from evalkit.runner import EvalRunner

__all__ = ["EvalRunner", "GATES", "GateResult", "check_gates", "load_golden"]
