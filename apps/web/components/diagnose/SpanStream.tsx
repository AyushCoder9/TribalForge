"use client";

import clsx from "clsx";
import type { AgentSpan } from "@/lib/types";

const KIND_TONE: Record<string, string> = {
  plan: "bg-warn",
  retrieve: "bg-brand",
  bm25: "bg-muted",
  dense: "bg-muted",
  "rrf-fuse": "bg-muted",
  rerank: "bg-brand",
  reason: "bg-warn",
  verify: "bg-success",
};

export function SpanStream({
  spans,
  active,
}: {
  spans: AgentSpan[];
  active: boolean;
}) {
  const total = spans.reduce((s, x) => s + x.duration_ms, 0);
  const maxMs = Math.max(1500, ...spans.map((s) => s.duration_ms));

  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">Agent steps</span>
        <span className="flex items-center gap-3 text-xs text-muted">
          <span>
            {spans.length} span{spans.length !== 1 ? "s" : ""} ·{" "}
            {(total / 1000).toFixed(2)}s
          </span>
          {active && (
            <span className="flex items-center gap-1.5 text-brand">
              <span className="inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-brand" />
              streaming
            </span>
          )}
        </span>
      </div>

      <div className="divide-y divide-line2">
        {spans.length === 0 ? (
          <div className="px-5 py-10 text-center text-sm text-muted">
            Awaiting first span…
          </div>
        ) : (
          spans.map((s, i) => {
            const isChild = !!s.parent_id;
            const widthPct = Math.max(2, (s.duration_ms / maxMs) * 100);
            return (
              <div
                key={s.id}
                className="grid grid-cols-12 items-center gap-3 px-5 py-2.5 text-sm"
              >
                <span className="col-span-1 text-xs text-muted">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span
                  className={clsx(
                    "col-span-3",
                    isChild ? "pl-4 text-muted" : "font-medium text-ink",
                  )}
                >
                  {isChild && <span className="mr-1 text-muted">└</span>}
                  {s.name}
                </span>
                <span className="col-span-5">
                  <span className="block h-1.5 rounded bg-line2">
                    <span
                      className={clsx(
                        "block h-full rounded transition-all",
                        KIND_TONE[s.kind] ?? "bg-muted",
                      )}
                      style={{ width: `${widthPct}%`, opacity: 0.85 }}
                    />
                  </span>
                </span>
                <span className="col-span-2 text-right text-ink">
                  {(s.duration_ms / 1000).toFixed(2)}s
                </span>
                <span className="col-span-1 text-right text-xs text-muted">
                  {s.tokens_in + s.tokens_out > 0
                    ? `${s.tokens_in + s.tokens_out}t`
                    : "—"}
                </span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
