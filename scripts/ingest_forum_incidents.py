"""Promote forum threads (data/raw/forums/reddit.jsonl) into the incidents table.

Filter: must have a question >= 80 chars and a non-trivial machine guess.
Trust: SourceTrust.FORUM. Embedding is computed at insert time.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from apps.api.db.models import Incident
from apps.api.db.session import AsyncSessionLocal
from apps.api.rag.embedder import Embedder
from shared.enums import MachineKind, SourceTrust


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "forums" / "reddit.jsonl"


def _safe_machine(s: str | None) -> MachineKind:
    try:
        return MachineKind((s or "unknown").lower())
    except ValueError:
        return MachineKind.UNKNOWN


async def main() -> int:
    if not SRC.exists():
        print(f"missing {SRC} — run fetch_forums first", file=sys.stderr)
        return 1

    rows = [
        json.loads(line)
        for line in SRC.read_text().splitlines()
        if line.strip()
    ]
    print(f"considering {len(rows)} forum rows")
    embedder = Embedder()
    n_inserted = 0
    async with AsyncSessionLocal() as session:
        for r in rows:
            q = r.get("question") or ""
            if len(q) < 80:
                continue
            machine_kind = _safe_machine(r.get("machine_kind_guess"))
            if machine_kind is MachineKind.UNKNOWN:
                continue
            blob = f"{r.get('title') or ''}\n\n{q}"
            try:
                vec = await embedder.encode_one(blob)
            except Exception as exc:  # noqa: BLE001
                print(f"  embed err: {exc}", file=sys.stderr)
                continue

            inc = Incident(
                machine_kind=machine_kind.value,
                machine_model=None,
                symptom=q[:4000],
                root_cause="(unknown — forum thread, not yet curated)",
                fix="(unknown — see source URL)",
                page_refs=[],
                duration_minutes=None,
                promoted_to_corpus=False,
                captured_by=f"reddit:{r.get('subreddit')}",
                source_url=r.get("source_url"),
                source_id=r.get("thread_id"),
                trust=SourceTrust.FORUM.value,
                is_synthetic=False,
                embedding=vec,
            )
            session.add(inc)
            n_inserted += 1
            if n_inserted % 50 == 0:
                await session.commit()
        await session.commit()
    print(f"inserted {n_inserted} forum incidents")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
