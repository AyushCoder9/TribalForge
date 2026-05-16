#!/usr/bin/env python3
"""Reddit forum scraper using stdlib only — no uv sync required.

Scrapes the public r/<sub>/search.json endpoint. Polite: 2s per request,
ASCII identification in UA, retries on 429 with backoff.

Output: data/raw/forums/reddit.jsonl   (one row per post)
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "forums"
UA = "TribalForgeResearchBot/0.1 (academic research; respects robots.txt)"

# (subreddit, query, sort, time_filter)
QUERIES: list[tuple[str, str, str, str]] = [
    ("Maintenance", "pump cavitation", "top", "year"),
    ("Maintenance", "compressor trip alarm", "top", "year"),
    ("Maintenance", "cnc spindle", "top", "year"),
    ("Maintenance", "hvac chiller fault", "top", "year"),
    ("Machinists", "haas alarm spindle", "top", "all"),
    ("Machinists", "fanuc alarm servo", "top", "all"),
    ("Machinists", "ball screw thermal growth", "top", "all"),
    ("Machinists", "tool change carousel", "top", "all"),
    ("PLC", "alarm fault drive", "top", "all"),
    ("PLC", "encoder servo error", "top", "all"),
    ("AskEngineers", "pump npsh cavitation", "top", "all"),
    ("AskEngineers", "motor bearing vibration", "top", "all"),
    ("HVAC", "chiller condenser high pressure", "top", "year"),
    ("HVAC", "vrf error code communication", "top", "year"),
]

MACHINE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "pump": ("pump", "cavitation", "impeller", "seal leak", "npsh", "centrifugal"),
    "cnc": ("haas", "fanuc", "siemens", "mazak", "alarm", "cnc", "mill", "lathe", "spindle",
            "encoder", "ball screw", "tool change"),
    "compressor": ("compressor", "atlas copco", "scroll", "screw compressor",
                   "ingersoll rand", "airend"),
    "hvac": ("chiller", "hvac", "carrier", "trane", "vrf", "ahu", "refrigerant"),
    "motor": ("motor", "vfd", "vibration", "bearing", "winding", "phase imbalance"),
    "gearbox": ("gearbox", "reducer", "planetary", "cycloidal"),
}


def _guess_machine(text: str) -> str:
    low = text.lower()
    best = "unknown"
    best_count = 0
    for kind, kws in MACHINE_KEYWORDS.items():
        count = sum(1 for kw in kws if kw in low)
        if count > best_count:
            best, best_count = kind, count
    return best


def _http_get_json(url: str, retries: int = 3) -> dict | None:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 5 * (attempt + 1)
                print(f"    429 backoff {wait}s ...", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"    HTTP {e.code} {url}", file=sys.stderr)
            return None
        except Exception as exc:  # noqa: BLE001
            print(f"    ERR {exc} {url}", file=sys.stderr)
            return None
    return None


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "reddit.jsonl"
    seen_ids: set[str] = set()
    n_total = 0
    rows: list[dict] = []

    for sub, query, sort, t in QUERIES:
        params = urllib.parse.urlencode(
            {"q": query, "restrict_sr": "1", "sort": sort, "limit": "100", "t": t}
        )
        url = f"https://www.reddit.com/r/{sub}/search.json?{params}"
        print(f"  GET r/{sub} q='{query}' sort={sort} t={t}")
        time.sleep(2.0)
        data = _http_get_json(url)
        if not data:
            continue
        children = data.get("data", {}).get("children", [])
        added = 0
        for child in children:
            post = child.get("data", {})
            pid = post.get("id")
            if not pid or pid in seen_ids:
                continue
            text_blob = f"{post.get('title', '')} {post.get('selftext', '')}"
            if len(text_blob) < 80:
                continue
            seen_ids.add(pid)
            rows.append(
                {
                    "source": "reddit",
                    "source_url": f"https://www.reddit.com{post.get('permalink', '')}",
                    "thread_id": pid,
                    "subreddit": sub,
                    "query": query,
                    "title": post.get("title"),
                    "machine_kind_guess": _guess_machine(text_blob),
                    "question": post.get("selftext"),
                    "score": post.get("score"),
                    "num_comments": post.get("num_comments"),
                    "created_utc": post.get("created_utc"),
                    "scraped_at": datetime.now(tz=timezone.utc).isoformat(),
                }
            )
            added += 1
        n_total += added
        print(f"    +{added} new posts (total={n_total})")

    with out.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")

    print(f"\nWrote {len(rows)} unique posts -> {out}")

    # Distribution summary
    from collections import Counter

    by_machine = Counter(r["machine_kind_guess"] for r in rows)
    by_sub = Counter(r["subreddit"] for r in rows)
    print("\nBy machine guess:", dict(by_machine.most_common()))
    print("By subreddit:    ", dict(by_sub.most_common()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
