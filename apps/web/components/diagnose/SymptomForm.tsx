"use client";

import { useState } from "react";
import clsx from "clsx";
import type { DiagnoseRequest, MachineKind } from "@/lib/types";

const KINDS: { value: MachineKind; label: string }[] = [
  { value: "pump", label: "Pump" },
  { value: "compressor", label: "Compressor" },
  { value: "motor", label: "Motor" },
  { value: "turbine", label: "Turbine" },
  { value: "generator", label: "Generator" },
  { value: "other", label: "Other" },
];

const SAMPLES = [
  "CR15 vertical multi-stage pump — knocking + vibration above 60% BEP, started this week.",
  "Atlas Copco GA90 — pulling 28A unloaded, normally 18A. Oil temp climbing.",
  "Siemens 1LE1 75kW — bearing housing at 78°C after 4h run, IR thermography shows hot spot DE.",
];

export function SymptomForm({
  onSubmit,
  disabled,
}: {
  onSubmit: (req: DiagnoseRequest) => void;
  disabled?: boolean;
}) {
  const [symptom, setSymptom] = useState(SAMPLES[0]);
  const [kind, setKind] = useState<MachineKind>("pump");
  const [model, setModel] = useState("CR15-04");

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (disabled || !symptom.trim()) return;
        onSubmit({
          symptom: symptom.trim(),
          machine_kind: kind,
          machine_model: model,
        });
      }}
      className="rounded-lg border border-line bg-surface shadow-card"
    >
      <div className="border-b border-line px-5 py-3">
        <h2 className="text-sm font-semibold text-ink">New diagnosis</h2>
      </div>

      <div className="space-y-4 p-5">
        <label className="block">
          <div className="text-sm font-medium text-ink">Symptom</div>
          <textarea
            value={symptom}
            onChange={(e) => setSymptom(e.target.value)}
            rows={4}
            className="mt-1.5 w-full resize-none rounded border border-line bg-bg px-3 py-2 text-sm text-ink outline-none focus:border-brand focus:bg-surface focus:ring-2 focus:ring-brand/20"
            placeholder="Describe the symptom in plain language…"
          />
        </label>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <div className="text-sm font-medium text-ink">Machine kind</div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {KINDS.map((k) => (
                <button
                  key={k.value}
                  type="button"
                  onClick={() => setKind(k.value)}
                  className={clsx(
                    "rounded border px-2.5 py-1 text-xs font-medium transition-colors",
                    kind === k.value
                      ? "border-brand bg-brand/10 text-brand"
                      : "border-line bg-surface text-muted hover:border-ink hover:text-ink",
                  )}
                >
                  {k.label}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="text-sm font-medium text-ink">Model</div>
            <input
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="mt-1.5 w-full rounded border border-line bg-bg px-3 py-1.5 text-sm text-ink outline-none focus:border-brand focus:bg-surface focus:ring-2 focus:ring-brand/20"
              placeholder="e.g. CR15-04"
            />
          </div>
        </div>

        <div>
          <div className="text-xs font-medium uppercase tracking-wide text-muted">
            Sample symptoms
          </div>
          <div className="mt-1.5 space-y-1">
            {SAMPLES.map((s, i) => (
              <button
                key={i}
                type="button"
                onClick={() => setSymptom(s)}
                className="block w-full truncate rounded border-l-2 border-transparent pl-2 text-left text-sm text-muted transition-colors hover:border-brand hover:text-ink"
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center justify-end pt-1">
          <button
            type="submit"
            disabled={disabled}
            className={clsx(
              "rounded px-4 py-2 text-sm font-medium transition-colors",
              disabled
                ? "cursor-not-allowed border border-line bg-line2 text-muted"
                : "bg-brand text-white hover:bg-brandDark",
            )}
          >
            {disabled ? "Running…" : "Diagnose"}
          </button>
        </div>
      </div>
    </form>
  );
}
