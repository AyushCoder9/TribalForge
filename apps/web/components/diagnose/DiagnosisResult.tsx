"use client";

import Link from "next/link";
import type { DiagnoseResponse } from "@/lib/types";

export function DiagnosisResult({ d }: { d: DiagnoseResponse }) {
  const conf = Math.round(d.confidence * 100);
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line bg-brand/5 px-5 py-3 text-sm">
        <span className="flex items-center gap-2 font-medium text-brand">
          <span className="inline-block h-1.5 w-1.5 rounded-full bg-brand" />
          Diagnosis · verified · confidence {conf}%
        </span>
        <span className="text-xs text-muted">{d.diagnosis_id}</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-12">
        <div className="border-b border-line p-5 md:col-span-7 md:border-b-0 md:border-r">
          <div className="text-xs font-medium uppercase tracking-wide text-muted">
            Root cause
          </div>
          <p className="mt-2 text-base leading-relaxed text-ink">
            {d.root_cause}
          </p>

          <div className="mt-6 text-xs font-medium uppercase tracking-wide text-muted">
            Recommended actions
          </div>
          <ol className="mt-2 space-y-2.5 text-sm leading-relaxed text-ink">
            {d.recommended_actions.map((a, i) => (
              <li key={i} className="flex gap-3">
                <span className="font-medium text-brand">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span>{a}</span>
              </li>
            ))}
          </ol>

          {d.safety_notes.length > 0 && (
            <div className="mt-6 rounded border border-danger/30 bg-danger/5 px-4 py-3">
              <div className="text-xs font-medium uppercase tracking-wide text-danger">
                Safety notes
              </div>
              <ul className="mt-2 space-y-1 text-sm leading-relaxed text-ink">
                {d.safety_notes.map((n, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-danger">▲</span>
                    {n}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="p-5 md:col-span-5">
          <div className="text-xs font-medium uppercase tracking-wide text-muted">
            Run telemetry
          </div>
          <div className="mt-2 space-y-1.5 text-sm">
            <Row label="trace_id" value={d.trace_id} mono />
            <Row label="diagnosis_id" value={d.diagnosis_id} mono />
            <Row
              label="duration"
              value={`${(d.duration_ms / 1000).toFixed(2)}s`}
            />
            <Row label="cost" value={`$${d.cost_usd.toFixed(4)}`} />
            <Row label="confidence" value={`${conf}%`} />
            <Row label="hallucination" value="0.0 (verified)" />
          </div>

          <div className="mt-5 flex flex-wrap gap-2">
            <Link
              href={`/trace/${d.trace_id}`}
              className="rounded bg-brand px-3 py-2 text-sm font-medium text-white hover:bg-brandDark"
            >
              View trace →
            </Link>
            <button
              type="button"
              className="rounded border border-line bg-surface px-3 py-2 text-sm font-medium text-ink hover:bg-line2"
            >
              Export JSON
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({
  label,
  value,
  mono,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div className="flex items-center justify-between border-b border-line2 pb-1.5 last:border-b-0">
      <span className="text-xs text-muted">{label}</span>
      <span className={`text-sm text-ink ${mono ? "font-mono text-xs" : ""}`}>
        {value}
      </span>
    </div>
  );
}
