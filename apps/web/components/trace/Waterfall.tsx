"use client";

import clsx from "clsx";
import type { AgentSpan } from "@/lib/types";

const KIND_COLOR: Record<string, string> = {
  plan: "bg-warn/70",
  retrieve: "bg-brand/60",
  bm25: "bg-muted/60",
  dense: "bg-muted/60",
  "rrf-fuse": "bg-muted/60",
  rerank: "bg-brand/70",
  reason: "bg-warn/80",
  verify: "bg-success/70",
};

export function Waterfall({
  spans,
  selectedId,
  onSelect,
}: {
  spans: AgentSpan[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  if (spans.length === 0) return null;
  const start = Math.min(...spans.map((s) => +new Date(s.started_at)));
  const end = Math.max(
    ...spans.map((s) => +new Date(s.started_at) + s.duration_ms),
  );
  const total = end - start;

  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">Waterfall</span>
        <span className="text-xs text-muted">
          {(total / 1000).toFixed(3)}s end-to-end
        </span>
      </div>

      <div className="grid grid-cols-12 gap-0 border-b border-line2 px-5 py-1.5 text-xs text-muted">
        <span className="col-span-3">Step</span>
        <span className="relative col-span-9">
          {Array.from({ length: 6 }).map((_, i) => (
            <span
              key={i}
              className="absolute top-0 -translate-x-1/2"
              style={{ left: `${(i / 5) * 100}%` }}
            >
              {((total * i) / 5 / 1000).toFixed(2)}s
            </span>
          ))}
        </span>
      </div>

      <div className="divide-y divide-line2">
        {spans.map((s, i) => {
          const offset = ((+new Date(s.started_at) - start) / total) * 100;
          const width = Math.max(0.6, (s.duration_ms / total) * 100);
          const isChild = !!s.parent_id;
          const selected = s.id === selectedId;
          return (
            <button
              type="button"
              key={s.id}
              onClick={() => onSelect(s.id)}
              className={clsx(
                "grid w-full grid-cols-12 items-center gap-3 px-5 py-2 text-left text-sm hover:bg-line2/50",
                selected && "bg-brand/5",
              )}
            >
              <span
                className={clsx(
                  "col-span-3 truncate",
                  isChild ? "pl-4 text-muted" : "font-medium text-ink",
                )}
              >
                <span className="mr-2 text-xs text-muted">
                  {String(i + 1).padStart(2, "0")}
                </span>
                {isChild && "└ "}
                {s.name}
              </span>
              <span className="relative col-span-9 h-5">
                {Array.from({ length: 6 }).map((_, k) => (
                  <span
                    key={k}
                    className="absolute bottom-0 top-0 w-px bg-line2"
                    style={{ left: `${(k / 5) * 100}%` }}
                  />
                ))}
                <span
                  className={clsx(
                    "absolute top-1/2 h-2.5 -translate-y-1/2 rounded transition-all",
                    KIND_COLOR[s.kind] ?? "bg-muted/40",
                    selected && "ring-1 ring-brand",
                  )}
                  style={{ left: `${offset}%`, width: `${width}%` }}
                />
                <span
                  className="absolute top-1/2 -translate-y-1/2 text-xs text-ink"
                  style={{ left: `calc(${offset + width}% + 6px)` }}
                >
                  {(s.duration_ms / 1000).toFixed(2)}s
                </span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
