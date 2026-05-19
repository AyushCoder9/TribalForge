"use client";

import { motion } from "framer-motion";
import {
  IconShield,
  IconTarget,
  IconCheck,
  IconBook,
  IconLayers,
  IconReplay,
} from "@/components/ui/Icons";

const FEATURES = [
  {
    Icon: IconShield,
    title: "Auditable provenance",
    body: "Every claim cites OEM manuals, regulator failure DBs, or vetted tribal notes. Trust tier flows into the prompt and into the UI.",
  },
  {
    Icon: IconTarget,
    title: "Specific, not general",
    body: "Narrow to pumps, CNC, compressors, HVAC, motors. Deep grounding beats a general assistant on a focused domain.",
  },
  {
    Icon: IconCheck,
    title: "Eval-gated releases",
    body: "Six hard thresholds — recall, citation, accuracy, hallucination, p95, cost — run on every PR. Regression blocks merge.",
  },
  {
    Icon: IconBook,
    title: "Tribal knowledge capture",
    body: "Confirmed fixes from the field get promoted back into the corpus. Senior engineers retire — their judgment doesn't.",
  },
  {
    Icon: IconLayers,
    title: "Hybrid retrieval",
    body: "BM25 + dense pgvector ANN fused with reciprocal rank, cross-encoder rerank. Zero hyperparameters, robust to drift.",
  },
  {
    Icon: IconReplay,
    title: "Replayable traces",
    body: "Every diagnosis emits a span DAG. Inspect, diff, replay. Catch regressions before they ship.",
  },
];

export function Features() {
  return (
    <section className="mx-auto max-w-7xl px-6 py-20">
      <div className="mx-auto max-w-2xl text-center">
        <div className="text-xs font-semibold uppercase tracking-wide text-brand">
          Capabilities
        </div>
        <h2 className="mt-2 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
          Built for the parts that matter.
        </h2>
        <p className="mt-3 text-base text-muted">
          A small set of features, executed deeply — chosen for a customer who
          will read the diff before they ship it.
        </p>
      </div>

      <div className="mt-12 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((f, i) => (
          <motion.div
            key={f.title}
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{ duration: 0.45, delay: i * 0.05 }}
            className="card-hover rounded-lg border border-line bg-surface p-6"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-md bg-brand/10 text-brand">
              <f.Icon size={20} />
            </div>
            <h3 className="mt-4 text-base font-semibold text-ink">
              {f.title}
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-muted">{f.body}</p>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
