import Link from "next/link";

export function Footer() {
  return (
    <footer className="mt-24 border-t border-line bg-surface2">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-6 py-12 md:grid-cols-4">
        <div className="md:col-span-2">
          <Link href="/" className="flex items-center gap-2">
            <span className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-brand text-white">
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M12 2L4 5v6c0 5 3.5 9 8 11 4.5-2 8-6 8-11V5l-8-3z" />
              </svg>
            </span>
            <span className="text-base font-semibold tracking-tightish text-ink">
              TribalForge
            </span>
          </Link>
          <p className="mt-3 max-w-sm text-sm text-muted">
            Domain-specific RAG + agent for industrial equipment diagnosis.
            Auditable. Eval-gated. Built for the field.
          </p>
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-wide text-muted">
            Product
          </div>
          <ul className="mt-3 space-y-2 text-sm">
            <li>
              <Link href="/diagnose" className="text-ink hover:text-brand">
                Diagnose
              </Link>
            </li>
            <li>
              <Link href="/trace/demo" className="text-ink hover:text-brand">
                Trace explorer
              </Link>
            </li>
            <li>
              <Link href="/evals" className="text-ink hover:text-brand">
                Eval dashboard
              </Link>
            </li>
            <li>
              <Link href="/demo" className="text-ink hover:text-brand">
                Live demo
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-wide text-muted">
            Resources
          </div>
          <ul className="mt-3 space-y-2 text-sm">
            <li>
              <Link href="/demo" className="text-ink hover:text-brand">
                Getting started
              </Link>
            </li>
            <li>
              <Link href="/evals" className="text-ink hover:text-brand">
                Methodology
              </Link>
            </li>
            <li className="text-muted">v0.1.0 · MIT licensed</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-6 py-4 text-xs text-muted md:flex-row md:items-center">
          <span>© {new Date().getFullYear()} TribalForge. All rights reserved.</span>
          <span>Built with care for the maintenance engineering community.</span>
        </div>
      </div>
    </footer>
  );
}
