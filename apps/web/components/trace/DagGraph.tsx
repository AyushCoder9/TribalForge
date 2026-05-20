"use client";

import { useMemo } from "react";
import type { AgentSpan } from "@/lib/types";

const KIND_COLOR: Record<string, string> = {
  plan: "#d97706",
  retrieve: "#2563eb",
  bm25: "#6b7280",
  dense: "#6b7280",
  "rrf-fuse": "#6b7280",
  rerank: "#2563eb",
  reason: "#d97706",
  verify: "#16a34a",
};

interface Node {
  span: AgentSpan;
  x: number;
  y: number;
  w: number;
  h: number;
}

export function DagGraph({
  spans,
  selectedId,
  onSelect,
}: {
  spans: AgentSpan[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { nodes, edges, width, height } = useMemo(
    () => layout(spans),
    [spans],
  );

  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">DAG</span>
        <span className="text-xs text-muted">
          {spans.length} spans · click to inspect
        </span>
      </div>
      <div className="overflow-x-auto p-5">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          width="100%"
          style={{ maxWidth: width, minWidth: 320 }}
        >
          <defs>
            <marker
              id="dag-arrow"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#9ca3af" />
            </marker>
          </defs>

          {edges.map((e, i) => (
            <path
              key={i}
              d={edgePath(e.from, e.to)}
              fill="none"
              stroke="#d1d5db"
              strokeWidth="1"
              markerEnd="url(#dag-arrow)"
            />
          ))}

          {nodes.map((n) => {
            const c = KIND_COLOR[n.span.kind] ?? "#374151";
            const selected = n.span.id === selectedId;
            return (
              <g
                key={n.span.id}
                onClick={() => onSelect(n.span.id)}
                style={{ cursor: "pointer" }}
              >
                <rect
                  x={n.x}
                  y={n.y}
                  width={n.w}
                  height={n.h}
                  rx="6"
                  fill="#ffffff"
                  stroke={selected ? "#2563eb" : "#e5e7eb"}
                  strokeWidth={selected ? 2 : 1}
                />
                <text
                  x={n.x + 12}
                  y={n.y + 20}
                  fontSize="12"
                  fontWeight="600"
                  fill={c}
                >
                  {n.span.name}
                </text>
                <text
                  x={n.x + 12}
                  y={n.y + 38}
                  fontSize="11"
                  fill="#6b7280"
                >
                  {(n.span.duration_ms / 1000).toFixed(2)}s
                </text>
                {n.span.cost_usd > 0 && (
                  <text
                    x={n.x + n.w - 12}
                    y={n.y + 38}
                    textAnchor="end"
                    fontSize="11"
                    fill="#6b7280"
                  >
                    ${n.span.cost_usd.toFixed(4)}
                  </text>
                )}
                {n.span.tokens_in + n.span.tokens_out > 0 && (
                  <text
                    x={n.x + n.w - 12}
                    y={n.y + 20}
                    textAnchor="end"
                    fontSize="11"
                    fill="#9ca3af"
                  >
                    {n.span.tokens_in + n.span.tokens_out}t
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

function layout(spans: AgentSpan[]): {
  nodes: Node[];
  edges: { from: Node; to: Node }[];
  width: number;
  height: number;
} {
  const NODE_W = 170;
  const NODE_H = 50;
  const COL_GAP = 90;
  const ROW_GAP = 28;
  const PAD = 20;

  const cols: AgentSpan[][] = [];
  spans
    .filter((s) => !s.parent_id)
    .forEach((s, i) => {
      cols[i] = [s];
    });
  spans
    .filter((s) => s.parent_id)
    .forEach((s) => {
      const parentIdx = cols.findIndex((c) => c[0]?.id === s.parent_id);
      if (parentIdx >= 0) cols[parentIdx].push(s);
    });

  const nodes: Node[] = [];
  cols.forEach((col, ci) => {
    col.forEach((s, ri) => {
      nodes.push({
        span: s,
        x: PAD + ci * (NODE_W + COL_GAP),
        y: PAD + ri * (NODE_H + ROW_GAP),
        w: NODE_W,
        h: NODE_H,
      });
    });
  });

  const nodeFor = (id: string) => nodes.find((n) => n.span.id === id)!;
  const edges: { from: Node; to: Node }[] = [];

  spans.forEach((s) => {
    if (s.parent_id) {
      const from = nodeFor(s.parent_id);
      const to = nodeFor(s.id);
      if (from && to) edges.push({ from, to });
    }
  });

  const topLevel = spans.filter((s) => !s.parent_id);
  for (let i = 0; i < topLevel.length - 1; i++) {
    edges.push({
      from: nodeFor(topLevel[i].id),
      to: nodeFor(topLevel[i + 1].id),
    });
  }

  const width =
    PAD * 2 + cols.length * NODE_W + (cols.length - 1) * COL_GAP;
  const maxCol = Math.max(...cols.map((c) => c.length));
  const height = PAD * 2 + maxCol * NODE_H + (maxCol - 1) * ROW_GAP;

  return { nodes, edges, width, height };
}

function edgePath(from: Node, to: Node) {
  const sameCol = from.x === to.x;
  if (sameCol) {
    const x = from.x + from.w / 2;
    return `M ${x} ${from.y + from.h} L ${x} ${to.y}`;
  }
  const fx = from.x + from.w;
  const fy = from.y + from.h / 2;
  const tx = to.x;
  const ty = to.y + to.h / 2;
  const mx = (fx + tx) / 2;
  return `M ${fx} ${fy} L ${mx} ${fy} L ${mx} ${ty} L ${tx} ${ty}`;
}
