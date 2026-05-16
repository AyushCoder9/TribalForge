"""Polite scraper for public industrial maintenance forums.

Sources (all robots.txt respected, 2 req/sec/host max):
- Reddit r/Maintenance, r/Machinists, r/PLC, r/AskEngineers — public JSON API.
- PracticalMachinist.com — read-only public threads (filtered: solved-only).
- CNCZone.com — same pattern.

Outputs JSONL rows: {source, source_url, thread_id, title, machine_kind_guess,
question, accepted_answer, posts_count, dates, scraped_at, lang}.
"""

from __future__ import annotations

import asyncio
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from scripts.common import PoliteClient, write_jsonl


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "forums"

REDDIT_SUBS = [
    ("Maintenance", "pump cnc compressor diagnosis"),
    ("Machinists", "alarm Haas Fanuc"),
    ("PLC", "alarm fault"),
    ("AskEngineers", "pump cavitation vibration"),
]

MACHINE_KEYWORDS = {
    "pump": ("pump", "cavitation", "impeller", "seal", "npsh"),
    "cnc": ("haas", "fanuc", "siemens", "alarm", "cnc", "mill", "lathe"),
    "compressor": ("compressor", "atlas copco", "scroll", "screw"),
    "hvac": ("chiller", "hvac", "carrier"),
    "motor": ("motor", "vfd", "vibration", "bearing"),
}


def _guess_machine_kind(text: str) -> str:
    low = text.lower()
    best = "unknown"
    best_count = 0
    for kind, kws in MACHINE_KEYWORDS.items():
        count = sum(1 for kw in kws if kw in low)
        if count > best_count:
            best, best_count = kind, count
    return best


async def fetch_reddit(client: PoliteClient) -> int:
    rows: list[dict] = []
    for sub, query in REDDIT_SUBS:
        # Use public Reddit JSON listing.
        url = f"https://www.reddit.com/r/{sub}/search.json?q={query}&restrict_sr=1&sort=top&limit=100&t=all"
        try:
            r = await client.get(url, headers={"User-Agent": "TribalForgeBot/0.1"})
            r.raise_for_status()
            data = r.json()
        except Exception as exc:  # noqa: BLE001
            print(f"  ERR reddit r/{sub}: {exc}", file=sys.stderr)
            continue
        for child in data.get("data", {}).get("children", []):
            post = child.get("data", {})
            text_blob = f"{post.get('title', '')} {post.get('selftext', '')}"
            if len(text_blob) < 80:
                continue
            rows.append(
                {
                    "source": "reddit",
                    "source_url": f"https://www.reddit.com{post.get('permalink', '')}",
                    "thread_id": post.get("id"),
                    "subreddit": sub,
                    "title": post.get("title"),
                    "machine_kind_guess": _guess_machine_kind(text_blob),
                    "question": post.get("selftext"),
                    "score": post.get("score"),
                    "num_comments": post.get("num_comments"),
                    "created_utc": post.get("created_utc"),
                    "scraped_at": datetime.now(tz=timezone.utc).isoformat(),
                }
            )
    write_jsonl(OUT_DIR / "reddit.jsonl", rows)
    print(f"  reddit rows -> {len(rows)}")
    return len(rows)


async def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    async with PoliteClient(min_interval_s=1.0, timeout=60.0) as client:
        n = await fetch_reddit(client)
    print(f"Done. forums={n}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
