"use client";

import type { AgentSpan } from "@/lib/types";

export function SpanDetail({ span }: { span: AgentSpan | null }) {
  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">Span inspector</span>
        <span className="font-mono text-xs text-muted">{span ? span.id : "—"}</span>
      </div>

      {span ? (
        <div className="space-y-4 p-5">
          <div>
            <div className="text-xs font-medium uppercase tracking-wide text-muted">
              Kind / name
            </div>
            <div className="mt-1 text-base">
              <span className="font-semibold text-ink">{span.kind}</span>
              <span className="text-muted"> / {span.name}</span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-sm">
            <Stat
              label="status"
              value={span.status}
              tone={span.status === "ok" ? "success" : "danger"}
            />
            <Stat label="duration" value={`${span.duration_ms} ms`} />
            <Stat
              label="tokens"
              value={`${span.tokens_in + span.tokens_out}`}
            />
            <Stat label="cost" value={`$${span.cost_usd.toFixed(4)}`} />
          </div>

          <div>
            <div className="text-xs font-medium uppercase tracking-wide text-muted">
              Attrs
            </div>
            <pre className="mt-1 max-h-72 overflow-auto rounded border border-line bg-bg p-3 font-mono text-xs text-ink">
              {JSON.stringify(span.attrs, null, 2)}
            </pre>
          </div>

          <div>
            <div className="text-xs font-medium uppercase tracking-wide text-muted">
              Started
            </div>
            <div className="mt-1 font-mono text-xs text-ink">
              {span.started_at}
            </div>
          </div>
        </div>
      ) : (
        <div className="px-5 py-12 text-center text-sm text-muted">
          Select a span to inspect.
        </div>
      )}
    </div>
  );
}

function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone?: "success" | "danger";
}) {
  const c =
    tone === "success"
      ? "text-success"
      : tone === "danger"
        ? "text-danger"
        : "text-ink";
  return (
    <div className="rounded border border-line bg-bg p-2.5">
      <div className="text-xs text-muted">{label}</div>
      <div className={`mt-0.5 font-semibold ${c}`}>{value}</div>
    </div>
  );
}
