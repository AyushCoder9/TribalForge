"""Generate synthetic incidents anchored to real manual passages.

Pipeline:
1. Read chunks from data/processed/manual_chunks_sample.jsonl (post-ingest).
2. For a random sample of ~N chunks, ask the reasoner LLM to invent a realistic
   field incident that maps to that passage (root cause discoverable via the
   chunk).
3. Validate w/ a second LLM judge that the synth incident actually requires
   that chunk's content to solve. Drop if not.
4. Write to data/synth/incidents_synth.jsonl with is_synthetic=true.

Provider: OpenAI-compatible client routed to Groq/Gemini/OpenAI/Anthropic.
Defaults: reasoner=gemini-2.5-flash, validator=llama-3.1-8b-instant on Groq.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import sys
from pathlib import Path

from openai import AsyncOpenAI

from scripts.common import write_jsonl


ROOT = Path(__file__).resolve().parents[1]
CHUNKS_IN = ROOT / "data" / "processed" / "manual_chunks_sample.jsonl"
OUT = ROOT / "data" / "synth" / "incidents_synth.jsonl"

_BASES = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "openai": "https://api.openai.com/v1",
}


def _client(backend: str) -> AsyncOpenAI:
    keys = {
        "groq": os.environ.get("GROQ_API_KEY", ""),
        "gemini": os.environ.get("GEMINI_API_KEY", ""),
        "openai": os.environ.get("OPENAI_API_KEY", ""),
    }
    return AsyncOpenAI(api_key=keys[backend], base_url=_BASES[backend])


SYS_GEN = """You are a senior maintenance engineer w/ 25 years of factory floor
experience in India. Given an excerpt from an OEM technical manual, invent ONE
realistic field-failure scenario whose correct diagnosis requires the excerpt's
content.

Output STRICT JSON:
{
  "machine_kind": "pump|cnc|hvac|compressor|motor|gearbox",
  "machine_model": "<short model id>",
  "symptom": "<technician's plain-English first report, 1-3 sentences>",
  "root_cause": "<concise root cause anchored in the excerpt>",
  "fix": "<step-by-step fix, 2-5 sentences>",
  "page_refs": ["<manual section / page hint>"],
  "duration_minutes": <int 20..240>,
  "difficulty": "easy|medium|hard"
}
- Use realistic Indian factory context where natural.
- Do NOT invent part numbers or specs not in the excerpt."""

SYS_VAL = """You are an auditor. Given (manual_excerpt, synth_incident_json),
decide if the incident's root_cause is actually supported by the excerpt and
the fix is realistic.

Output STRICT JSON: {"valid": <bool>, "reason": "<<=20w>"}"""


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=400, help="Target synthetic incident count")
    parser.add_argument("--gen-backend", default="gemini", choices=list(_BASES))
    parser.add_argument("--gen-model", default="gemini-2.5-flash")
    parser.add_argument("--val-backend", default="groq", choices=list(_BASES))
    parser.add_argument("--val-model", default="llama-3.1-8b-instant")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()

    if not CHUNKS_IN.exists():
        print(f"missing {CHUNKS_IN} — run `make ingest` first to produce chunks", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    chunks = [json.loads(line) for line in CHUNKS_IN.read_text().splitlines() if line.strip()]
    rng.shuffle(chunks)
    pool = chunks[: args.n * 3]  # over-sample, drop invalids

    gen_client = _client(args.gen_backend)
    val_client = _client(args.val_backend)

    async def one(chunk: dict) -> dict | None:
        text = chunk.get("text", "")
        if len(text) < 200:
            return None
        try:
            gen = await gen_client.chat.completions.create(
                model=args.gen_model,
                max_tokens=600,
                temperature=0.4,
                messages=[
                    {"role": "system", "content": SYS_GEN},
                    {"role": "user", "content": f"MANUAL EXCERPT:\n{text[:1500]}"},
                ],
                response_format={"type": "json_object"},
            )
            text_gen = gen.choices[0].message.content or "{}"
            incident = json.loads(text_gen)
        except Exception as exc:  # noqa: BLE001
            print(f"  gen err: {exc}", file=sys.stderr)
            return None

        try:
            val = await val_client.chat.completions.create(
                model=args.val_model,
                max_tokens=120,
                temperature=0.0,
                messages=[
                    {"role": "system", "content": SYS_VAL},
                    {
                        "role": "user",
                        "content": (
                            f"MANUAL EXCERPT:\n{text[:1200]}\n\nINCIDENT JSON:\n{json.dumps(incident)}"
                        ),
                    },
                ],
                response_format={"type": "json_object"},
            )
            v = json.loads(val.choices[0].message.content or "{}")
            if not v.get("valid"):
                return None
        except Exception:
            return None

        incident["source_chunk_id"] = chunk.get("chunk_id")
        incident["source_document_id"] = chunk.get("document_id")
        incident["is_synthetic"] = True
        return incident

    sem = asyncio.Semaphore(args.concurrency)

    async def gated(c):
        async with sem:
            return await one(c)

    print(f"Generating up to {args.n} synthetic incidents from {len(pool)} candidate chunks "
          f"({args.gen_backend}:{args.gen_model} -> {args.val_backend}:{args.val_model})...")
    results = await asyncio.gather(*(gated(c) for c in pool))
    out_rows = [r for r in results if r is not None][: args.n]

    n = write_jsonl(OUT, out_rows)
    print(f"Wrote {n} -> {OUT}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
