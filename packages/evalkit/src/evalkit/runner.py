"""Runs golden suite against a live TribalForge API and computes EvalMetrics."""

from __future__ import annotations

import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from shared.schemas import (
    DiagnoseResponse,
    Diagnosis,
    EvalCase,
    EvalMetrics,
    EvalRunResult,
)

from evalkit.golden import load_golden
from evalkit.metrics.citation import score_citation_precision
from evalkit.metrics.diagnosis import score_diagnosis
from evalkit.metrics.perf import summarize_perf
from evalkit.metrics.retrieval import recall_at_k


class EvalRunner:
    def __init__(
        self,
        api_base: str = "http://localhost:8000",
        golden_path: str | os.PathLike[str] = "data/golden/eval_set_v1.jsonl",
        out_dir: str | os.PathLike[str] = "data/eval_runs",
        concurrency: int = 4,
        model_reasoner: str = "claude-sonnet-4-6",
        model_fast: str = "claude-haiku-4-5-20251001",
        git_sha: str | None = None,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.golden_path = Path(golden_path)
        self.out_dir = Path(out_dir)
        self.concurrency = concurrency
        self.model_reasoner = model_reasoner
        self.model_fast = model_fast
        self.git_sha = git_sha

    async def run(self, suite: str = "golden") -> EvalRunResult:
        cases = load_golden(self.golden_path)
        if not cases:
            raise RuntimeError(f"empty golden set at {self.golden_path}")

        started = datetime.utcnow()
        sem = asyncio.Semaphore(self.concurrency)

        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
            async def _one(case: EvalCase) -> dict[str, Any]:
                async with sem:
                    return await self._score_case(client, case)

            per_case: list[dict[str, Any]] = await asyncio.gather(
                *(_one(c) for c in cases), return_exceptions=False
            )

        metrics = self._aggregate(per_case)

        result = EvalRunResult(
            run_id=uuid4(),
            suite=suite,
            started_at=started,
            finished_at=datetime.utcnow(),
            git_sha=self.git_sha,
            model_reasoner=self.model_reasoner,
            model_fast=self.model_fast,
            metrics=metrics,
            per_case=per_case,
        )

        self._persist(result)
        return result

    async def _score_case(self, client: httpx.AsyncClient, case: EvalCase) -> dict[str, Any]:
        payload = {
            "machine_kind": case.machine_kind.value,
            "machine_model": case.machine_model,
            "symptom": case.symptom_query,
            "context": None,
            "stream": False,
        }
        t0 = time.perf_counter()
        try:
            r = await client.post(f"{self.api_base}/diagnose", json=payload)
            r.raise_for_status()
            data = r.json()
        except Exception as exc:
            return {
                "case_id": case.id,
                "error": str(exc),
                "passed": False,
                "latency_ms": (time.perf_counter() - t0) * 1000,
                "cost_usd": 0.0,
                "scores": {},
            }

        resp = DiagnoseResponse.model_validate(data)
        diag: Diagnosis = resp.diagnosis

        retrieved_doc_ids = [str(c.document_id) for c in resp.retrieval.candidates]
        r_at_5 = recall_at_k(retrieved_doc_ids, case.must_cite_doc_ids, k=5)

        citation_prec, citation_verdicts = await score_citation_precision(diag.citations)
        diag_score, hallucination_judge, judge_raw = await score_diagnosis(case, diag)

        hallucination = (
            hallucination_judge
            or (diag.verifier is not None and diag.verifier.hallucination_detected)
        )

        passed = (
            r_at_5 >= 0.5
            and citation_prec >= 0.6
            and diag_score >= 0.5
            and not hallucination
        )
        return {
            "case_id": case.id,
            "passed": passed,
            "latency_ms": resp.latency_ms,
            "cost_usd": resp.cost_usd,
            "scores": {
                "recall_at_5": r_at_5,
                "citation_precision": citation_prec,
                "diagnosis": diag_score,
                "hallucination": hallucination,
            },
            "judge_raw": judge_raw,
            "citation_verdicts": citation_verdicts,
            "trace_id": str(resp.trace_id),
        }

    def _aggregate(self, per_case: list[dict[str, Any]]) -> EvalMetrics:
        good = [p for p in per_case if "error" not in p]
        if not good:
            raise RuntimeError("no successful cases — agent or API is broken")

        latencies = [float(p["latency_ms"]) for p in good]
        costs = [float(p["cost_usd"]) for p in good]
        perf = summarize_perf(latencies, costs)

        recalls = [float(p["scores"]["recall_at_5"]) for p in good]
        cprecs = [float(p["scores"]["citation_precision"]) for p in good]
        dscores = [float(p["scores"]["diagnosis"]) for p in good]
        halluc = [bool(p["scores"]["hallucination"]) for p in good]
        passed = sum(1 for p in good if p.get("passed"))

        return EvalMetrics(
            retrieval_recall_at_5=sum(recalls) / len(recalls),
            citation_precision=sum(cprecs) / len(cprecs),
            diagnosis_accuracy=sum(dscores) / len(dscores),
            hallucination_rate=sum(halluc) / len(halluc),
            p50_latency_ms=perf["p50_latency_ms"],
            p95_latency_ms=perf["p95_latency_ms"],
            p99_latency_ms=perf["p99_latency_ms"],
            mean_cost_usd=perf["mean_cost_usd"],
            n_cases=len(per_case),
            n_passed=passed,
        )

    def _persist(self, result: EvalRunResult) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.out_dir / f"{result.started_at:%Y%m%dT%H%M%S}-{result.run_id}.json"
        with out_path.open("w", encoding="utf-8") as fh:
            json.dump(result.model_dump(mode="json"), fh, indent=2, default=str)

        latest = self.out_dir / "latest.json"
        with latest.open("w", encoding="utf-8") as fh:
            json.dump(result.model_dump(mode="json"), fh, indent=2, default=str)
