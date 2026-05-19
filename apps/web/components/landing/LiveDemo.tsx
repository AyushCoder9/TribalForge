"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { MOCK_SPANS, MOCK_DIAGNOSIS, MOCK_CITATIONS } from "@/lib/mocks";
import { TRUST_META } from "@/lib/trust";
import { IconArrowRight } from "@/components/ui/Icons";

const KIND_COLOR: Record<string, string> = {
  plan: "bg-warn",
  retrieve: "bg-brand",
  bm25: "bg-muted",
  dense: "bg-muted",
  "rrf-fuse": "bg-muted",
  rerank: "bg-brand",
  reason: "bg-warn",
  verify: "bg-success",
};

export function LiveDemo() {
  const [step, setStep] = useState(0);
  const [showResult, setShowResult] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const run = async () => {
      while (!cancelled) {
        setStep(0);
        setShowResult(false);
        await wait(900);
        for (let i = 1; i <= MOCK_SPANS.length; i++) {
          if (cancelled) return;
          setStep(i);
          await wait(420);
        }
        if (cancelled) return;
        setShowResult(true);
        await wait(5200);
      }
    };
    run();
    return () => {
      cancelled = true;
    };
  }, []);

  const visibleSpans = MOCK_SPANS.slice(0, step);
  const maxMs = Math.max(1500, ...MOCK_SPANS.map((s) => s.duration_ms));

  return (
    <section className="mx-auto max-w-7xl px-6 py-20">
      <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-14">
        <div className="lg:col-span-4">
          <div className="text-xs font-semibold uppercase tracking-wide text-brand">
            Live demo
          </div>
          <h2 className="mt-2 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
            Watch the agent work.
          </h2>
          <p className="mt-4 text-base leading-relaxed text-muted">
            A real trace, looping. Symptom in, plan → retrieve → rerank →
            reason → verify, citations out — every step measured.
          </p>
          <Link
            href="/diagnose"
            className="btn-primary mt-6 inline-flex items-center gap-2 rounded-md px-4 py-2.5 text-sm font-medium"
          >
            Run it yourself
            <IconArrowRight size={16} />
          </Link>

          <dl className="mt-8 grid grid-cols-2 gap-3 text-sm">
            <Mini label="Reasoner" value="Frontier LLM" />
            <Mini label="Embedder" value="1024-dim dense" />
            <Mini label="Reranker" value="Cross-encoder" />
            <Mini label="Storage" value="Postgres + ANN" />
          </dl>
        </div>

        <div className="lg:col-span-8">
          <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-soft">
            {/* Window chrome */}
            <div className="flex items-center justify-between border-b border-line bg-surface2 px-4 py-2.5">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-danger/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-warn/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-success/70" />
              </div>
              <span className="font-mono text-xs text-muted">
                POST /diagnose · stream
              </span>
              <span className="text-xs text-muted">{step === 0 ? "idle" : showResult ? "done" : "streaming"}</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-12">
              {/* Symptom + spans */}
              <div className="border-b border-line p-5 md:col-span-7 md:border-b-0 md:border-r">
                <div className="text-xs font-medium uppercase tracking-wide text-muted">
                  Symptom
                </div>
                <p className="mt-1.5 font-mono text-sm text-ink">
                  CR15 vertical multi-stage pump — knocking + vibration above
                  60% BEP.
                </p>

                <div className="mt-5 text-xs font-medium uppercase tracking-wide text-muted">
                  Agent steps
                </div>
                <div className="mt-2 space-y-1.5">
                  {visibleSpans.map((s, i) => (
                    <motion.div
                      key={s.id}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.25 }}
                      className="grid grid-cols-12 items-center gap-2 text-sm"
                    >
                      <span className="col-span-2 font-mono text-xs text-muted">
                        {String(i + 1).padStart(2, "0")}
                      </span>
                      <span
                        className={`col-span-3 ${s.parent_id ? "pl-3 text-muted" : "font-medium text-ink"}`}
                      >
                        {s.parent_id && "└ "}
                        {s.name}
                      </span>
                      <span className="col-span-5">
                        <span className="block h-1.5 rounded bg-line2">
                          <motion.span
                            initial={{ width: 0 }}
                            animate={{
                              width: `${Math.max(2, (s.duration_ms / maxMs) * 100)}%`,
                            }}
                            transition={{ duration: 0.5, ease: "easeOut" }}
                            className={`block h-full rounded ${KIND_COLOR[s.kind] ?? "bg-muted"}`}
                            style={{ opacity: 0.85 }}
                          />
                        </span>
                      </span>
                      <span className="col-span-2 text-right text-xs text-muted">
                        {(s.duration_ms / 1000).toFixed(2)}s
                      </span>
                    </motion.div>
                  ))}
                  {visibleSpans.length === 0 && (
                    <div className="py-6 text-center text-xs text-muted">
                      Waiting for planner…
                    </div>
                  )}
                </div>

                {showResult && (
                  <motion.div
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4 }}
                    className="mt-5"
                  >
                    <div className="text-xs font-medium uppercase tracking-wide text-brand">
                      Root cause · {Math.round(MOCK_DIAGNOSIS.confidence * 100)}% confidence
                    </div>
                    <p className="mt-1.5 text-sm leading-relaxed text-ink">
                      Suction-side cavitation from NPSH-available falling below
                      NPSH-required at the inducer. Likely upstream: partial
                      suction strainer fouling.
                    </p>
                  </motion.div>
                )}
              </div>

              {/* Citations */}
              <div className="p-5 md:col-span-5">
                <div className="text-xs font-medium uppercase tracking-wide text-muted">
                  Citations
                </div>
                <div className="mt-2 space-y-2">
                  {showResult ? (
                    MOCK_CITATIONS.slice(0, 3).map((c, i) => {
                      const t = TRUST_META[c.trust];
                      return (
                        <motion.div
                          key={c.id}
                          initial={{ opacity: 0, y: 6 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ duration: 0.3, delay: i * 0.08 }}
                          className="rounded border border-line bg-bg p-2.5"
                        >
                          <div className={`text-[11px] font-medium ${t.color}`}>
                            {t.short} · {c.vendor}
                          </div>
                          <div className="mt-0.5 line-clamp-2 text-sm text-ink">
                            {c.title}
                          </div>
                        </motion.div>
                      );
                    })
                  ) : (
                    <div className="py-8 text-center text-xs text-muted">
                      Awaiting reasoner output…
                    </div>
                  )}
                </div>

                {showResult && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.4 }}
                    className="mt-4 grid grid-cols-2 gap-2 text-xs"
                  >
                    <Mini label="duration" value="5.87s" />
                    <Mini label="cost" value="$0.0297" />
                  </motion.div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function Mini({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-line bg-bg px-3 py-2">
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-0.5 text-sm font-semibold text-ink">{value}</div>
    </div>
  );
}

function wait(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}
