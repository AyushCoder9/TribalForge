"use client";

import clsx from "clsx";
import type { EvalRun } from "@/lib/types";

export function RunHistory({ runs }: { runs: EvalRun[] }) {
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">Run history</span>
        <span className="text-xs text-muted">{runs.length} runs</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[920px] text-sm">
          <thead className="text-left text-xs uppercase tracking-wide text-muted">
            <tr className="border-b border-line">
              <th className="px-5 py-2 font-medium">When</th>
              <th className="px-5 py-2 font-medium">Git</th>
              <th className="px-5 py-2 font-medium">recall@5</th>
              <th className="px-5 py-2 font-medium">citation</th>
              <th className="px-5 py-2 font-medium">accuracy</th>
              <th className="px-5 py-2 font-medium">halluc</th>
              <th className="px-5 py-2 font-medium">p95</th>
              <th className="px-5 py-2 font-medium">cost</th>
              <th className="px-5 py-2 text-right font-medium">Gate</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((r) => (
              <tr
                key={r.id}
                className="border-b border-line2 last:border-b-0 hover:bg-bg"
              >
                <td className="px-5 py-2 text-muted">{ago(r.started_at)}</td>
                <td className="px-5 py-2 font-mono text-xs text-brand">
                  {r.git_sha?.slice(0, 7) ?? "—"}
                </td>
                <td className="px-5 py-2 text-ink">
                  {r.metrics["recall@5"].toFixed(3)}
                </td>
                <td className="px-5 py-2 text-ink">
                  {r.metrics.citation_precision.toFixed(3)}
                </td>
                <td className="px-5 py-2 text-ink">
                  {r.metrics.diagnosis_accuracy.toFixed(3)}
                </td>
                <td className="px-5 py-2 text-ink">
                  {r.metrics.hallucination_rate.toFixed(3)}
                </td>
                <td className="px-5 py-2 text-ink">
                  {(r.metrics.p95_latency_ms / 1000).toFixed(1)}s
                </td>
                <td className="px-5 py-2 text-ink">
                  ${r.metrics.mean_cost_usd.toFixed(4)}
                </td>
                <td
                  className={clsx(
                    "px-5 py-2 text-right text-xs font-medium",
                    r.passed ? "text-success" : "text-danger",
                  )}
                >
                  {r.passed ? "PASS" : "FAIL"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function ago(iso: string) {
  const d = +new Date(iso);
  const diff = (Date.now() - d) / 86400000;
  if (diff < 1) return "today";
  if (diff < 2) return "1d ago";
  return `${Math.round(diff)}d ago`;
}
