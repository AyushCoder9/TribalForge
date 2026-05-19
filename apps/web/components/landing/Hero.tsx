"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { IconArrowRight, IconSparkles } from "@/components/ui/Icons";

export function Hero() {
  return (
    <section className="relative overflow-hidden border-b border-line">
      {/* Background layers */}
      <div className="dot-grid pointer-events-none absolute inset-0 opacity-50" />
      <div className="orb pointer-events-none absolute -right-32 -top-40 h-[480px] w-[480px] rounded-full" />
      <div className="orb pointer-events-none absolute -left-40 bottom-0 h-[360px] w-[360px] rounded-full opacity-60" />

      <div className="relative mx-auto max-w-7xl px-6 py-20 md:py-28">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="inline-flex items-center gap-2 rounded-full border border-line bg-surface/70 px-3 py-1 text-xs text-muted backdrop-blur"
        >
          <IconSparkles size={12} className="text-brand" />
          <span>RAG + agent · provenance-first · eval-gated</span>
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.08 }}
          className="mt-6 max-w-4xl text-4xl font-semibold leading-[1.05] tracking-tightish text-ink md:text-6xl"
        >
          Auditable AI diagnosis for{" "}
          <span className="text-brand">industrial equipment.</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.16 }}
          className="mt-5 max-w-2xl text-base leading-relaxed text-muted md:text-lg"
        >
          Field techs describe a symptom. TribalForge returns a stepped diagnosis
          with citations from real OEM manuals, regulator failure databases, and
          vetted tribal notes — plus a replayable trace of every decision the
          agent made.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.24 }}
          className="mt-8 flex flex-wrap items-center gap-3"
        >
          <Link
            href="/diagnose"
            className="btn-primary inline-flex items-center gap-2 rounded-md px-5 py-3 text-sm font-medium"
          >
            Try the console
            <IconArrowRight size={16} />
          </Link>
          <Link
            href="/demo"
            className="inline-flex items-center gap-2 rounded-md border border-line bg-surface px-5 py-3 text-sm font-medium text-ink transition-colors hover:border-brand/40 hover:text-brand"
          >
            See how it works
          </Link>
          <span className="ml-2 inline-flex items-center gap-2 text-xs text-muted">
            <span className="live-dot" /> All 6 CI gates passing
          </span>
        </motion.div>

        {/* Stat strip */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.34 }}
          className="mt-14 grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line md:grid-cols-4"
        >
          <Stat label="OEM manuals" value="13" />
          <Stat label="Corpus chunks" value="3.5k" />
          <Stat label="Golden cases" value="80" />
          <Stat label="p95 latency" value="6.2s" />
        </motion.div>
      </div>
    </section>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-surface px-5 py-4">
      <div className="text-xs uppercase tracking-wide text-muted">{label}</div>
      <div className="mt-0.5 text-2xl font-semibold text-ink">{value}</div>
    </div>
  );
}
