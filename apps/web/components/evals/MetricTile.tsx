"use client";

import clsx from "clsx";
import { Sparkline } from "./Sparkline";

export function MetricTile({
  label,
  value,
  unit,
  gate,
  pass,
  series,
  invertGood = false,
}: {
  label: string;
  value: string;
  unit?: string;
  gate: string;
  pass: boolean;
  series: number[];
  invertGood?: boolean;
}) {
  return (
    <div
      className={clsx(
        "card-hover rounded-lg border bg-surface p-4 shadow-card",
        pass ? "border-line" : "border-danger/40",
      )}
    >
      <div className="flex items-center justify-between">
        <div className="text-xs font-medium uppercase tracking-wide text-muted">
          {label}
        </div>
        <span
          className={clsx(
            "rounded-full px-2 py-0.5 text-xs font-medium",
            pass
              ? "bg-success/10 text-success"
              : "bg-danger/10 text-danger",
          )}
        >
          {pass ? "PASS" : "FAIL"}
        </span>
      </div>
      <div className="mt-2 flex items-baseline gap-1.5">
        <span className="text-2xl font-semibold text-ink">{value}</span>
        {unit && <span className="text-sm text-muted">{unit}</span>}
      </div>
      <div className="mt-3">
        <Sparkline
          values={series}
          color={pass ? "#2563eb" : "#dc2626"}
          invert={invertGood}
        />
      </div>
      <div className="mt-2 flex items-center justify-between text-xs text-muted">
        <span>gate</span>
        <span>{gate}</span>
      </div>
    </div>
  );
}
