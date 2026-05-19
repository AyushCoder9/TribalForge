"use client";

import { useState, useCallback } from "react";
import { SymptomForm } from "@/components/diagnose/SymptomForm";
import { SpanStream } from "@/components/diagnose/SpanStream";
import { CitationCard } from "@/components/diagnose/CitationCard";
import { DiagnosisResult } from "@/components/diagnose/DiagnosisResult";
import { streamDiagnose } from "@/lib/api";
import type {
  AgentSpan,
  DiagnoseRequest,
  DiagnoseResponse,
} from "@/lib/types";

type Phase = "idle" | "streaming" | "done" | "error";

export default function DiagnosePage() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [spans, setSpans] = useState<AgentSpan[]>([]);
  const [result, setResult] = useState<DiagnoseResponse | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const onSubmit = useCallback(async (req: DiagnoseRequest) => {
    setPhase("streaming");
    setSpans([]);
    setResult(null);
    setErrMsg(null);
    try {
      for await (const ev of streamDiagnose(req)) {
        if (ev.event === "span") setSpans((s) => [...s, ev.span]);
        if (ev.event === "final") {
          setResult(ev.payload);
          setPhase("done");
        }
        if (ev.event === "error") {
          setErrMsg(ev.message);
          setPhase("error");
        }
      }
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : "stream failed");
      setPhase("error");
    }
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-6 py-10">
      <header className="mb-8">
        <div className="text-xs font-semibold uppercase tracking-wide text-brand">
          Console
        </div>
        <h1 className="mt-1 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
          Diagnose
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-muted md:text-base">
          Describe a symptom. Get a stepped diagnosis with citations and a
          replayable trace.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          <SymptomForm onSubmit={onSubmit} disabled={phase === "streaming"} />
          {(phase === "streaming" || spans.length > 0) && (
            <SpanStream spans={spans} active={phase === "streaming"} />
          )}
          {result && <DiagnosisResult d={result} />}
          {phase === "error" && (
            <div className="rounded border border-danger/40 bg-danger/5 px-4 py-3 text-sm text-danger">
              {errMsg}
            </div>
          )}
        </div>

        <aside className="space-y-5 lg:col-span-5">
          <CitationsPanel
            result={result}
            active={phase === "streaming"}
            idle={phase === "idle"}
          />
        </aside>
      </div>
    </div>
  );
}

function CitationsPanel({
  result,
  active,
  idle,
}: {
  result: DiagnoseResponse | null;
  active: boolean;
  idle: boolean;
}) {
  const cites = result?.citations ?? [];
  return (
    <div className="rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-4 py-2.5 text-sm">
        <span className="font-medium text-ink">Citations</span>
        <span className="text-xs text-muted">
          {cites.length} item{cites.length !== 1 ? "s" : ""}
        </span>
      </div>
      <div className="space-y-2 p-3">
        {cites.length === 0 ? (
          <div className="px-2 py-10 text-center text-sm text-muted">
            {idle
              ? "Submit a symptom to see citations."
              : active
                ? "Awaiting reasoner…"
                : "No citations."}
          </div>
        ) : (
          cites.map((c, i) => <CitationCard key={c.id} c={c} index={i} />)
        )}
      </div>
    </div>
  );
}
