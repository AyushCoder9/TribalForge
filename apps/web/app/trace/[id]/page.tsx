"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { DagGraph } from "@/components/trace/DagGraph";
import { Waterfall } from "@/components/trace/Waterfall";
import { SpanDetail } from "@/components/trace/SpanDetail";
import { getTrace } from "@/lib/api";
import type { TraceDag } from "@/lib/types";

export default function TracePage() {
  const params = useParams<{ id: string }>();
  const id = params?.id ?? "demo";
  const [trace, setTrace] = useState<TraceDag | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    getTrace(id).then(setTrace);
  }, [id]);

  const selected = trace?.nodes.find((n) => n.id === selectedId) ?? null;

  return (
    <div className="mx-auto max-w-7xl px-6 py-10">
      <header className="mb-6">
        <div className="text-xs font-semibold uppercase tracking-wide text-brand">
          Trace · {id}
        </div>
        <h1 className="mt-1 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
          Span explorer
        </h1>
        {trace && (
          <p className="mt-2 max-w-3xl text-sm text-muted">
            <span className="text-muted">Query: </span>
            <span className="text-ink">{trace.query}</span>
          </p>
        )}

        {trace && (
          <div className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-5">
            <Tile label="Spans" value={String(trace.nodes.length)} />
            <Tile
              label="End-to-end"
              value={`${(trace.total_duration_ms / 1000).toFixed(2)}s`}
            />
            <Tile label="Tokens" value={trace.total_tokens.toLocaleString()} />
            <Tile label="Cost" value={`$${trace.total_cost_usd.toFixed(4)}`} />
            <Tile label="Status" value="verified" tone="success" />
          </div>
        )}
      </header>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {trace ? (
          <>
            <div className="space-y-5 lg:col-span-8">
              <Waterfall
                spans={trace.nodes}
                selectedId={selectedId}
                onSelect={setSelectedId}
              />
              <DagGraph
                spans={trace.nodes}
                selectedId={selectedId}
                onSelect={setSelectedId}
              />
            </div>
            <div className="lg:col-span-4">
              <SpanDetail span={selected} />
            </div>
          </>
        ) : (
          <div className="col-span-12 rounded-lg border border-line bg-surface p-12 text-center text-sm text-muted shadow-card">
            Loading trace…
          </div>
        )}
      </div>
    </div>
  );
}

function Tile({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone?: "success";
}) {
  return (
    <div className="rounded-lg border border-line bg-surface p-3 shadow-card">
      <div className="text-xs text-muted">{label}</div>
      <div
        className={`mt-0.5 text-lg font-semibold ${tone === "success" ? "text-success" : "text-ink"}`}
      >
        {value}
      </div>
    </div>
  );
}
