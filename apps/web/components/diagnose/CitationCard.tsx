"use client";

import { useState } from "react";
import clsx from "clsx";
import type { Citation } from "@/lib/types";
import { TRUST_META } from "@/lib/trust";

export function CitationCard({ c, index }: { c: Citation; index: number }) {
  const [open, setOpen] = useState(false);
  const t = TRUST_META[c.trust];

  const highlighted = highlight(c.snippet, c.highlighted);

  return (
    <div className={clsx("rounded border", t.bg)}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="w-full text-left hover:bg-line2/40"
      >
        <div className="flex items-center justify-between border-b border-line2 px-3 py-1.5 text-xs">
          <span className="flex items-center gap-2">
            <span className={`font-medium ${t.color}`}>{t.short}</span>
            <span className="text-muted">·</span>
            <span className="text-muted">
              cite #{String(index + 1).padStart(2, "0")}
            </span>
          </span>
          <span className="text-muted">{open ? "−" : "+"}</span>
        </div>
        <div className="px-3 py-2.5">
          <div className="text-sm font-medium text-ink">{c.title}</div>
          <div className="mt-1 text-xs text-muted">
            {c.vendor} · {c.section}
            {c.page && ` · p.${c.page}`}
          </div>
        </div>
      </button>

      {open && (
        <div className="border-t border-line2 bg-surface p-3">
          <p className="text-sm leading-relaxed text-ink">{highlighted}</p>
          {c.highlighted.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1">
              {c.highlighted.map((h) => (
                <span
                  key={h}
                  className="rounded border border-line bg-bg px-2 py-0.5 text-xs text-warn"
                >
                  {h}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function highlight(text: string, tokens: string[]) {
  if (!tokens.length) return text;
  const re = new RegExp(`(${tokens.map(escape).join("|")})`, "gi");
  const parts = text.split(re);
  return parts.map((p, i) =>
    tokens.some((t) => t.toLowerCase() === p.toLowerCase()) ? (
      <mark key={i} className="rounded bg-warn/20 px-0.5 text-ink">
        {p}
      </mark>
    ) : (
      <span key={i}>{p}</span>
    ),
  );
}

function escape(s: string) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
