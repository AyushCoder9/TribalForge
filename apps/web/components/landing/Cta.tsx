"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { IconArrowRight } from "@/components/ui/Icons";

export function Cta() {
  return (
    <section className="mx-auto max-w-7xl px-6 pb-24 pt-8">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.5 }}
        transition={{ duration: 0.5 }}
        className="relative overflow-hidden rounded-2xl border border-line bg-surface px-8 py-14 text-center md:px-14"
      >
        <div className="orb pointer-events-none absolute -right-32 -top-20 h-[320px] w-[320px] rounded-full" />
        <div className="orb pointer-events-none absolute -left-32 -bottom-20 h-[320px] w-[320px] rounded-full opacity-60" />

        <div className="relative">
          <h2 className="mx-auto max-w-2xl text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
            See a diagnosis come together in under 8 seconds.
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-base text-muted">
            Open the console, pick a sample symptom, and watch the agent reason
            with citations.
          </p>
          <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/diagnose"
              className="btn-primary inline-flex items-center gap-2 rounded-md px-5 py-3 text-sm font-medium"
            >
              Launch console
              <IconArrowRight size={16} />
            </Link>
            <Link
              href="/trace/demo"
              className="inline-flex items-center gap-2 rounded-md border border-line bg-bg px-5 py-3 text-sm font-medium text-ink hover:border-brand/40 hover:text-brand"
            >
              View example trace
            </Link>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
