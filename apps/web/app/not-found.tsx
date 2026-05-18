import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col items-start px-5 py-24">
      <div className="text-xs font-medium uppercase tracking-wide text-muted">
        404 · not found
      </div>
      <h1 className="mt-2 text-4xl font-semibold tracking-tight text-ink">
        Page not found
      </h1>
      <p className="mt-3 max-w-md text-sm text-muted">
        The route you requested isn&apos;t in the manifest. Head back home or open
        the diagnose console.
      </p>
      <div className="mt-6 flex gap-2">
        <Link
          href="/"
          className="rounded bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brandDark"
        >
          Home
        </Link>
        <Link
          href="/diagnose"
          className="rounded border border-line bg-surface px-4 py-2 text-sm font-medium text-ink hover:bg-line2"
        >
          Diagnose
        </Link>
      </div>
    </div>
  );
}
