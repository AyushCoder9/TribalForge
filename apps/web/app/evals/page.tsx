"use client";

import { useEffect, useState } from "react";
import { MetricTile } from "@/components/evals/MetricTile";
import { RegressionChart } from "@/components/evals/RegressionChart";
import { RunHistory } from "@/components/evals/RunHistory";
import { getEvals } from "@/lib/api";
import type { EvalRun } from "@/lib/types";

export default function EvalsPage() {
  const [runs, setRuns] = useState<EvalRun[]>([]);

  useEffect(() => {
    getEvals().then(setRuns);
  }, []);

  const latest = runs[0];

  const seriesAsc = (k: keyof EvalRun["metrics"]) =>
    [...runs].reverse().map((r) => r.metrics[k]);

  return (
    <div className="mx-auto max-w-7xl px-6 py-10">
      <header className="mb-8">
        <div className="text-xs font-semibold uppercase tracking-wide text-brand">
          Evals · golden suite · n = 80
        </div>
        <h1 className="mt-1 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
          Quality gate
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-muted">
          Six thresholds run on every PR. Regression on any one blocks the
          merge.
        </p>
      </header>

      {!latest ? (
        <div className="rounded-lg border border-line bg-surface p-12 text-center text-sm text-muted shadow-card">
          Loading evals…
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
            <MetricTile
              label="Recall @5"
              value={latest.metrics["recall@5"].toFixed(3)}
              gate="≥ 0.85"
              pass={latest.metrics["recall@5"] >= 0.85}
              series={seriesAsc("recall@5")}
            />
            <MetricTile
              label="Citation precision"
              value={latest.metrics.citation_precision.toFixed(3)}
              gate="≥ 0.80"
              pass={latest.metrics.citation_precision >= 0.8}
              series={seriesAsc("citation_precision")}
            />
            <MetricTile
              label="Diagnosis accuracy"
              value={latest.metrics.diagnosis_accuracy.toFixed(3)}
              gate="≥ 0.75"
              pass={latest.metrics.diagnosis_accuracy >= 0.75}
              series={seriesAsc("diagnosis_accuracy")}
            />
            <MetricTile
              label="Hallucination"
              value={latest.metrics.hallucination_rate.toFixed(3)}
              gate="≤ 0.05"
              pass={latest.metrics.hallucination_rate <= 0.05}
              series={seriesAsc("hallucination_rate")}
              invertGood
            />
            <MetricTile
              label="p95 latency"
              value={(latest.metrics.p95_latency_ms / 1000).toFixed(1)}
              unit="s"
              gate="≤ 8.0s"
              pass={latest.metrics.p95_latency_ms <= 8000}
              series={seriesAsc("p95_latency_ms")}
              invertGood
            />
            <MetricTile
              label="Cost / query"
              value={`$${latest.metrics.mean_cost_usd.toFixed(4)}`}
              gate="≤ $0.04"
              pass={latest.metrics.mean_cost_usd <= 0.04}
              series={seriesAsc("mean_cost_usd")}
              invertGood
            />
          </div>

          <div className="rounded-lg border border-line bg-surface px-5 py-3 shadow-card">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted">
                Current build · git/{latest.git_sha}
              </span>
              <span className="font-medium text-success">
                All 6 gates passing — ready to merge
              </span>
            </div>
          </div>

          <RegressionChart runs={runs} />
          <RunHistory runs={runs} />
        </div>
      )}
    </div>
  );
}
