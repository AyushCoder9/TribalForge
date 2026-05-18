"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import { ThemeToggle } from "./ThemeToggle";

const LINKS = [
  { href: "/", label: "Home" },
  { href: "/demo", label: "Demo" },
  { href: "/diagnose", label: "Diagnose" },
  { href: "/trace/demo", label: "Trace" },
  { href: "/evals", label: "Evals" },
];

export function Nav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-bg/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-2 text-ink">
          <span className="relative inline-flex h-6 w-6 items-center justify-center rounded-md bg-brand text-white">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2L4 5v6c0 5 3.5 9 8 11 4.5-2 8-6 8-11V5l-8-3z" />
            </svg>
          </span>
          <span className="text-base font-semibold tracking-tightish">TribalForge</span>
        </Link>

        <nav className="hidden items-center gap-1 text-sm md:flex">
          {LINKS.map((l) => {
            const active =
              l.href === "/"
                ? pathname === "/"
                : pathname.startsWith(l.href.replace("/demo", ""));
            return (
              <Link
                key={l.href}
                href={l.href}
                className={clsx(
                  "rounded-md px-3 py-1.5 transition-colors",
                  active
                    ? "bg-brand/10 text-brand"
                    : "text-muted hover:bg-line2 hover:text-ink",
                )}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link
            href="/diagnose"
            className="btn-primary hidden rounded-md px-3.5 py-1.5 text-sm font-medium md:inline-flex"
          >
            Open console
          </Link>
        </div>
      </div>
    </header>
  );
}
