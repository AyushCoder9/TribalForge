"use client";

import { useMemo } from "react";
import type { EvalRun } from "@/lib/types";

type Series = {
  key: string;
  label: string;
  color: string;
  values: number[];
};

export function RegressionChart({ runs }: { runs: EvalRun[] }) {
  const ordered = useMemo(
    () =>
      [...runs].sort(
        (a, b) => +new Date(a.started_at) - +new Date(b.started_at),
      ),
    [runs],
  );

  const series: Series[] = [
    {
      key: "recall@5",
      label: "recall@5",
      color: "#2563eb",
      values: ordered.map((r) => r.metrics["recall@5"]),
    },
    {
      key: "citation_precision",
      label: "citation",
      color: "#16a34a",
      values: ordered.map((r) => r.metrics.citation_precision),
    },
    {
      key: "diagnosis_accuracy",
      label: "accuracy",
      color: "#d97706",
      values: ordered.map((r) => r.metrics.diagnosis_accuracy),
    },
  ];

  const w = 720;
  const h = 220;
  const padL = 36;
  const padR = 12;
  const padT = 12;
  const padB = 24;

  const xs = (i: number) =>
    padL + (i / Math.max(1, ordered.length - 1)) * (w - padL - padR);

  const allVals = series.flatMap((s) => s.values);
  const yMin = Math.min(...allVals, 0.7);
  const yMax = Math.max(...allVals, 1.0);
  const ys = (v: number) => {
    const t = (v - yMin) / (yMax - yMin);
    return padT + (1 - t) * (h - padT - padB);
  };

  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-2.5 text-sm">
        <span className="font-medium text-ink">
          Regression · last {ordered.length} runs
        </span>
        <span className="flex gap-3 text-xs text-muted">
          {series.map((s) => (
            <span key={s.key} className="flex items-center gap-1.5">
              <span
                className="inline-block h-1.5 w-3 rounded"
                style={{ background: s.color }}
              />
              <span>{s.label}</span>
            </span>
          ))}
        </span>
      </div>
      <div className="p-4">
        <svg viewBox={`0 0 ${w} ${h}`} width="100%">
          {[yMin, (yMin + yMax) / 2, yMax].map((v, i) => (
            <g key={i}>
              <line
                x1={padL}
                y1={ys(v)}
                x2={w - padR}
                y2={ys(v)}
                stroke="#f3f4f6"
              />
              <text
                x={padL - 6}
                y={ys(v) + 3}
                textAnchor="end"
                fontSize="10"
                fill="#9ca3af"
              >
                {v.toFixed(2)}
              </text>
            </g>
          ))}

          {ordered.map((r, i) => (
            <text
              key={r.id}
              x={xs(i)}
              y={h - 6}
              textAnchor="middle"
              fontFamily="ui-monospace, monospace"
              fontSize="10"
              fill="#9ca3af"
            >
              {r.git_sha?.slice(0, 6) ?? "—"}
            </text>
          ))}

          {series.map((s) => {
            const d = s.values
              .map(
                (v, i) =>
                  `${i === 0 ? "M" : "L"} ${xs(i).toFixed(1)} ${ys(v).toFixed(1)}`,
              )
              .join(" ");
            return (
              <g key={s.key}>
                <path
                  d={d}
                  fill="none"
                  stroke={s.color}
                  strokeWidth="1.5"
                  strokeLinecap="round"
                />
                {s.values.map((v, i) => (
                  <circle
                    key={i}
                    cx={xs(i)}
                    cy={ys(v)}
                    r="2.5"
                    fill={s.color}
                  />
                ))}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
