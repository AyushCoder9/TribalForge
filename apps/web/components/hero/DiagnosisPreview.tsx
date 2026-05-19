"use client";

import Link from "next/link";
import { TRUST_META } from "@/lib/trust";
import { MOCK_CITATIONS, MOCK_DIAGNOSIS } from "@/lib/mocks";

export function DiagnosisPreview() {
  const conf = Math.round(MOCK_DIAGNOSIS.confidence * 100);
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-card">
      <div className="grid grid-cols-1 md:grid-cols-12">
        <div className="border-b border-line p-6 md:col-span-7 md:border-b-0 md:border-r">
          <div className="text-xs font-medium uppercase tracking-wide text-muted">
            Symptom
          </div>
          <p className="mt-2 text-sm text-ink">
            CR15 vertical multi-stage pump — knocking + vibration above 60% BEP.
            Started this week. Suction pressure normal.
          </p>

          <div className="mt-6 text-xs font-medium uppercase tracking-wide text-muted">
            Agent steps
          </div>
          <div className="mt-2 space-y-1.5 text-sm">
            {[
              { name: "plan", ms: 421, model: "fast" },
              { name: "retrieve", ms: 1213, model: "hybrid" },
              { name: "rerank", ms: 882, model: "cross-enc" },
              { name: "reason", ms: 3041, model: "frontier" },
              { name: "verify", ms: 311, model: "fast" },
            ].map((s, i) => (
              <div
                key={s.name}
                className="grid grid-cols-12 items-center gap-2 text-sm"
              >
                <span className="col-span-2 text-muted">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span className="col-span-2 font-medium text-ink">
                  {s.name}
                </span>
                <span className="col-span-5">
                  <span className="block h-1.5 rounded bg-line2">
                    <span
                      className="block h-full rounded bg-brand/70"
                      style={{ width: `${Math.min(100, s.ms / 35)}%` }}
                    />
                  </span>
                </span>
                <span className="col-span-2 text-right text-muted">
                  {(s.ms / 1000).toFixed(2)}s
                </span>
                <span className="col-span-1 text-right text-xs text-muted">
                  {s.model}
                </span>
              </div>
            ))}
          </div>

          <div className="mt-6 text-xs font-medium uppercase tracking-wide text-muted">
            Root cause · confidence {conf}%
          </div>
          <p className="mt-2 text-sm leading-relaxed text-ink">
            {MOCK_DIAGNOSIS.root_cause}
          </p>
        </div>

        <div className="p-6 md:col-span-5">
          <div className="text-xs font-medium uppercase tracking-wide text-muted">
            Citations · trust-tier ranked
          </div>
          <div className="mt-3 space-y-2">
            {MOCK_CITATIONS.slice(0, 3).map((c) => {
              const t = TRUST_META[c.trust];
              return (
                <div
                  key={c.id}
                  className="rounded border border-line bg-bg p-3"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className={`font-medium ${t.color}`}>{t.short}</span>
                    <span className="text-muted">{c.vendor}</span>
                  </div>
                  <div className="mt-1 text-sm font-medium text-ink">
                    {c.title}
                  </div>
                  <div className="mt-1 text-xs text-muted">
                    {c.section}
                    {c.page && ` · p.${c.page}`}
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-5 grid grid-cols-2 gap-2 text-sm">
            <Stat label="duration" value="5.87s" />
            <Stat label="tokens" value="6,217" />
            <Stat label="cost" value="$0.0297" />
            <Stat label="hallucination" value="0.0" />
          </div>

          <Link
            href="/diagnose"
            className="mt-5 inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brandDark"
          >
            Try it yourself →
          </Link>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-line bg-bg p-2.5">
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-0.5 font-semibold text-ink">{value}</div>
    </div>
  );
}
