"""evalkit CLI — `uv run python -m evalkit.cli run --suite golden --gates`."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from shared.schemas import EvalMetrics, EvalRunResult

from evalkit.gates import check_gates
from evalkit.runner import EvalRunner

app = typer.Typer(no_args_is_help=True, add_completion=False)
console = Console()


@app.command()
def run(
    suite: str = typer.Option("golden", help="Suite name (golden | smoke)"),
    api: str = typer.Option("http://localhost:8000", help="Base URL of TribalForge API"),
    golden: Path = typer.Option(
        Path("data/golden/eval_set_v1.jsonl"), help="Path to golden JSONL"
    ),
    out: Path = typer.Option(Path("data/eval_runs"), help="Output dir"),
    concurrency: int = typer.Option(4, help="Concurrent in-flight cases"),
    gates: bool = typer.Option(False, help="Apply CI gates and exit non-zero on failure"),
    baseline: Path | None = typer.Option(None, help="Path to baseline run JSON for regression check"),
    git_sha: str | None = typer.Option(None, help="Git SHA to record in run metadata"),
) -> None:
    """Run an eval suite end-to-end and optionally enforce gates."""
    runner = EvalRunner(
        api_base=api,
        golden_path=golden,
        out_dir=out,
        concurrency=concurrency,
        git_sha=git_sha,
    )
    result = asyncio.run(runner.run(suite=suite))
    _render_summary(result)

    if gates:
        baseline_metrics: EvalMetrics | None = None
        if baseline is not None and baseline.exists():
            baseline_obj = EvalRunResult.model_validate_json(baseline.read_text())
            baseline_metrics = baseline_obj.metrics

        gr = check_gates(result.metrics, baseline=baseline_metrics)
        _render_gate(gr)
        if not gr.passed:
            sys.exit(1)


@app.command()
def gates_only(
    current: Path = typer.Argument(..., help="Path to current run JSON"),
    baseline: Path | None = typer.Option(None, help="Path to baseline run JSON"),
) -> None:
    """Apply gates against an existing run JSON (no API call)."""
    cur = EvalRunResult.model_validate_json(current.read_text())
    base = EvalRunResult.model_validate_json(baseline.read_text()) if baseline else None
    gr = check_gates(cur.metrics, baseline=base.metrics if base else None)
    _render_summary(cur)
    _render_gate(gr)
    if not gr.passed:
        sys.exit(1)


@app.command()
def diff(
    a: Path = typer.Argument(..., help="Run A JSON"),
    b: Path = typer.Argument(..., help="Run B JSON"),
) -> None:
    """Show metric delta between two runs."""
    ra = EvalRunResult.model_validate_json(a.read_text())
    rb = EvalRunResult.model_validate_json(b.read_text())

    t = Table(title="Eval diff (B vs A)")
    t.add_column("Metric")
    t.add_column("A", justify="right")
    t.add_column("B", justify="right")
    t.add_column("Δ", justify="right")
    for k in ra.metrics.model_fields:
        va = float(getattr(ra.metrics, k))
        vb = float(getattr(rb.metrics, k))
        delta = vb - va
        t.add_row(k, f"{va:.4f}", f"{vb:.4f}", f"{delta:+.4f}")
    console.print(t)


def _render_summary(result: EvalRunResult) -> None:
    m = result.metrics
    t = Table(title=f"Eval run {result.run_id} — suite={result.suite}")
    t.add_column("Metric")
    t.add_column("Value", justify="right")
    for k in m.model_fields:
        t.add_row(k, f"{float(getattr(m, k)):.4f}")
    console.print(t)


def _render_gate(gr) -> None:
    if gr.passed:
        console.print("[bold green]All gates passed.[/bold green]")
    else:
        console.print("[bold red]Gate failures:[/bold red]")
        for f in gr.failures:
            console.print(f"  • {f}")


if __name__ == "__main__":
    app()
