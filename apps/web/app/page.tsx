import { Hero } from "@/components/landing/Hero";
import { Features } from "@/components/landing/Features";
import { HowItWorks } from "@/components/landing/HowItWorks";
import { LiveDemo } from "@/components/landing/LiveDemo";
import { GateTable } from "@/components/hero/GateTable";
import { Cta } from "@/components/landing/Cta";

export default function Home() {
  return (
    <>
      <Hero />
      <Features />
      <HowItWorks />
      <LiveDemo />

      <section className="mx-auto max-w-7xl px-6 py-20">
        <div className="mx-auto max-w-2xl text-center">
          <div className="text-xs font-semibold uppercase tracking-wide text-brand">
            CI eval gate
          </div>
          <h2 className="mt-2 text-3xl font-semibold tracking-tightish text-ink md:text-4xl">
            Six thresholds. No regression ships.
          </h2>
          <p className="mt-3 text-base text-muted">
            Run on every PR against the golden suite (n = 80).
          </p>
        </div>
        <div className="mt-10">
          <GateTable />
        </div>
      </section>

      <Cta />
    </>
  );
}
