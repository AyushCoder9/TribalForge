"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { LiveDemo } from "@/components/landing/LiveDemo";
import {
  IconArrowRight,
  IconCpu,
  IconActivity,
  IconCode,
} from "@/components/ui/Icons";

const STEPS = [
  {
    Icon: IconCode,
    n: "01",
    title: "Open the console",
    body: "Head to /diagnose. Pick a sample symptom or type your own. Select machine kind + (optional) model.",
    cta: { href: "/diagnose", label: "Open /diagnose" },
  },
  {
    Icon: IconActivity,
    n: "02",
    title: "Watch the agent run",
    body: "Spans stream in live: plan → retrieve → rerank → reason → verify. Each step shows duration, tokens, cost.",
    cta: { href: "/diagnose", label: "See it live" },
  },
  {
    Icon: IconCpu,
    n: "03",
    title: "Inspect the trace",
    body: "Click the trace ID to open the explorer: waterfall (Gantt), DAG layout, and per-span inspector with raw attrs.",
    cta: { href: "/trace/demo", label: "Open trace explorer" },
  },
];

export default function DemoPage() {
  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-line">
        <div className="dot-grid pointer-events-none absolute inset-0 opacity-40" />
        <div className="orb pointer-events-none absolute -right-20 -top-20 h-[360px] w-[360px] rounded-full" />
        <div className="relative mx-auto max-w-7xl px-6 py-16 md:py-20">
          <div className="text-xs font-semibold uppercase tracking-wide text-brand">
            Demo
          </div>
          <h1 className="mt-2 max-w-3xl text-4xl font-semibold tracking-tightish text-ink md:text-5xl">
            From symptom to cited diagnosis in three clicks.
          </h1>
          <p className="mt-4 max-w-2xl text-base text-muted md:text-lg">
            Walk through what TribalForge actually does. Each step links
            straight to the live console — no signup, no setup.
          </p>
        </div>
      </section>

      {/* Steps */}
      <section className="mx-auto max-w-7xl px-6 py-16">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
          {STEPS.map((s, i) => (
            <motion.div
              key={s.n}
              initial={{ opacity: 0, y: 14 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.4 }}
              transition={{ duration: 0.45, delay: i * 0.08 }}
              className="card-hover rounded-lg border border-line bg-surface p-6"
            >
              <div className="flex items-center gap-3">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-md bg-brand/10 text-brand">
                  <s.Icon size={18} />
                </div>
                <span className="font-mono text-sm text-muted">{s.n}</span>
              </div>
              <h3 className="mt-4 text-lg font-semibold text-ink">
                {s.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{s.body}</p>
              <Link
                href={s.cta.href}
                className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:text-brandDark"
              >
                {s.cta.label}
                <IconArrowRight size={14} />
              </Link>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Live looping demo */}
      <LiveDemo />

      {/* Sample queries */}
      <section className="mx-auto max-w-7xl px-6 pb-20">
        <div className="rounded-lg border border-line bg-surface p-6 md:p-8">
          <div className="text-xs font-semibold uppercase tracking-wide text-brand">
            Sample queries
          </div>
          <h2 className="mt-2 text-2xl font-semibold tracking-tightish text-ink">
            Try these symptoms.
          </h2>
          <p className="mt-2 text-sm text-muted">
            Copy any into the console. Each hits a different vendor + machine
            kind in the corpus.
          </p>
          <ul className="mt-5 space-y-2">
            <Sample
              kind="pump"
              text="CR15 vertical multi-stage pump — knocking + vibration above 60% BEP, started this week."
            />
            <Sample
              kind="compressor"
              text="Atlas Copco GA90 — pulling 28A unloaded, normally 18A. Oil temp climbing."
            />
            <Sample
              kind="cnc"
              text="Haas VF-2 — Z-axis ballscrew backlash 0.03mm new, currently 0.18mm. Surface finish degraded."
            />
            <Sample
              kind="motor"
              text="Siemens 1LE1 75kW — bearing housing at 78°C after 4h run, IR thermography shows hot spot DE."
            />
          </ul>
        </div>
      </section>
    </div>
  );
}

function Sample({ kind, text }: { kind: string; text: string }) {
  return (
    <li className="group flex items-center gap-4 rounded-md border border-line bg-bg p-3 transition-colors hover:border-brand/40">
      <span className="rounded bg-brand/10 px-2 py-0.5 text-xs font-medium text-brand">
        {kind}
      </span>
      <span className="flex-1 text-sm text-ink">{text}</span>
      <Link
        href="/diagnose"
        className="text-xs font-medium text-muted opacity-0 transition-opacity group-hover:opacity-100 hover:text-brand"
      >
        Try →
      </Link>
    </li>
  );
}
