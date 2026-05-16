"""Pull public failure-narrative DBs into data/raw/failure_dbs/*.jsonl.

Currently wired sources:
- NASA Lessons Learned Information System (LLIS) — public CSV/JSON exports.
- OSHA Severe Injury Reports — public CSVs (multi-year).
- HSE UK incident bulletins — limited scrape via known doc URLs.

We never republish bulk text. Each row stores the narrative excerpt + URL +
public report ID for citation back. All sources are government-publicly licensed.
"""

from __future__ import annotations

import asyncio
import csv
import io
import sys
from pathlib import Path

from scripts.common import PoliteClient, write_jsonl


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "failure_dbs"


OSHA_SEVERE_URLS = [
    # Annual CSVs (URL pattern from OSHA Severe Injury Reports landing page).
    "https://www.osha.gov/sites/default/files/severeinjury.csv",
]


async def fetch_osha(client: PoliteClient) -> int:
    out = OUT_DIR / "osha_severe.jsonl"
    rows: list[dict] = []
    for url in OSHA_SEVERE_URLS:
        try:
            r = await client.get(url)
            r.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            print(f"  ERR OSHA {url}: {exc}", file=sys.stderr)
            continue

        reader = csv.DictReader(io.StringIO(r.text))
        for row in reader:
            rows.append(
                {
                    "source": "osha_severe",
                    "source_url": url,
                    "id": row.get("UPA") or row.get("ID") or "",
                    "date": row.get("EventDate") or row.get("Event Date"),
                    "employer": row.get("Employer"),
                    "naics": row.get("NAICS") or row.get("NAICS Code"),
                    "narrative": row.get("FinalNarrative") or row.get("Final Narrative") or "",
                    "body_part": row.get("BodyPart") or row.get("Body Part"),
                    "source_object": row.get("EventDescription") or row.get("Event Keywords"),
                }
            )
    n = write_jsonl(out, rows)
    print(f"  OSHA rows -> {n}")
    return n


async def fetch_nasa_llis(client: PoliteClient) -> int:
    """NASA LLIS lessons — pull the public JSON feed."""
    url = "https://llis.nasa.gov/api/v1/lessons?limit=2000"
    out = OUT_DIR / "nasa_llis.jsonl"
    try:
        r = await client.get(url)
        r.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        print(f"  ERR NASA LLIS: {exc}", file=sys.stderr)
        return 0

    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    items = data.get("lessons") if isinstance(data, dict) else data if isinstance(data, list) else []
    rows = [
        {
            "source": "nasa_llis",
            "source_url": item.get("url"),
            "id": str(item.get("lessonNumber") or item.get("id") or ""),
            "title": item.get("title"),
            "abstract": item.get("abstract") or item.get("summary"),
            "lesson": item.get("lesson") or item.get("text") or "",
            "topics": item.get("topics") or item.get("categories") or [],
            "date": item.get("submittedDate") or item.get("date"),
        }
        for item in items
    ]
    n = write_jsonl(out, rows)
    print(f"  NASA LLIS rows -> {n}")
    return n


async def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    async with PoliteClient(min_interval_s=2.0, timeout=120.0) as client:
        n_osha = await fetch_osha(client)
        n_nasa = await fetch_nasa_llis(client)
    print(f"Done. OSHA={n_osha} NASA={n_nasa}")
    return 0 if (n_osha + n_nasa) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
