"use client";

import { motion } from "framer-motion";

const STEPS = [
  {
    n: "01",
    title: "Describe the symptom",
    body: "Pick a machine kind, optional model. Type the symptom in plain language — the way a field tech would say it out loud.",
  },
  {
    n: "02",
    title: "Agent retrieves + reasons",
    body: "Planner gates the work, hybrid retrieval pulls candidate chunks, a cross-encoder reranks, the reasoner drafts, a verifier checks every citation.",
  },
  {
    n: "03",
    title: "Get a cited diagnosis",
    body: "Root cause, ranked actions, safety notes — every claim links to a manual page, regulator entry, or vetted tribal note.",
  },
];

export function HowItWorks() {
  return (
    <section className="border-y border-line bg-surface2">
      <div className="mx-auto max-w-7xl px-6 py-20">
        <div className="mx-auto max-w-2xl text-center">
          <div className="text-xs font-semibold uppercase tracking-wide text-brand">
            How it works
          </div>
          <h2 className="mt-2 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
            Three steps. One trace. Every decision recoverable.
          </h2>
        </div>

        <div className="relative mt-14 grid grid-cols-1 gap-6 md:grid-cols-3">
          {/* Connecting line */}
          <div className="absolute left-[16%] right-[16%] top-12 hidden h-px bg-gradient-to-r from-transparent via-line to-transparent md:block" />

          {STEPS.map((s, i) => (
            <motion.div
              key={s.n}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.4 }}
              transition={{ duration: 0.5, delay: i * 0.08 }}
              className="relative rounded-lg border border-line bg-surface p-6"
            >
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line bg-bg font-mono text-sm font-medium text-brand">
                {s.n}
              </div>
              <h3 className="mt-4 text-lg font-semibold text-ink">
                {s.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{s.body}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
