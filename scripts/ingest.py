"""Main ingest entry. Walks data/raw/manuals and inserts chunks into Postgres.

Re-runnable. Documents are deduped by content hash. Chunk-level dedup falls
out because we delete-cascade on document recreate (we don't — we skip).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.models import Chunk as ChunkRow
from apps.api.db.session import AsyncSessionLocal, async_engine
from apps.api.rag.embedder import Embedder
from apps.api.rag.ingest import IngestDoc, Ingestor
from apps.api.rag.pdf_parse import extract_pages
from shared.enums import DocumentKind, MachineKind, SourceTrust


def _log(msg: str) -> None:
    print(msg, flush=True)


ROOT = Path(__file__).resolve().parents[1]
MANUALS_DIR = ROOT / "data" / "raw" / "manuals"
CHUNK_SAMPLE_OUT = ROOT / "data" / "processed" / "manual_chunks_sample.jsonl"


def _scan_manuals() -> list[tuple[Path, dict]]:
    """Sorted by file size ASCENDING — smaller PDFs finish first, giving early
    coverage of more vendors before larger files dominate wall-clock time.
    """
    out: list[tuple[Path, dict]] = []
    if not MANUALS_DIR.exists():
        return out
    for p in MANUALS_DIR.rglob("*.pdf"):
        meta_path = p.with_suffix(p.suffix + ".meta.json")
        if not meta_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text())
        except json.JSONDecodeError:
            continue
        out.append((p, meta))
    out.sort(key=lambda pm: pm[0].stat().st_size)
    return out


def _machine_kind(s: str) -> MachineKind:
    try:
        return MachineKind(s.lower())
    except ValueError:
        return MachineKind.UNKNOWN


async def _ingest_one(session: AsyncSession, embedder: Embedder, pdf_path: Path, meta: dict) -> int:
    _log(f"  parse {pdf_path.name}")
    pages = extract_pages(pdf_path)
    if not pages or sum(len(p[1]) for p in pages) < 500:
        _log(f"  ! empty/short text, skipping {pdf_path.name}")
        return 0

    doc = IngestDoc(
        title=meta.get("title") or pdf_path.stem,
        kind=DocumentKind.OEM_MANUAL.value,
        machine_kind=_machine_kind(meta.get("machine_kind", "unknown")).value,
        trust=SourceTrust.OEM.value,
        vendor=meta.get("vendor"),
        model=meta.get("model"),
        text="\n\n".join(t for _i, t in pages),
        pages=len(pages),
        source_url=meta.get("url"),
        source_id=meta.get("sha256"),
        is_synthetic=False,
        extra={"size_bytes": meta.get("size_bytes")},
        page_map=pages,
    )
    ingestor = Ingestor(session=session, embedder=embedder)
    row, n_chunks = await ingestor.ingest(doc)
    _log(f"  OK  {row.title}  doc_id={row.id}  chunks={n_chunks}")
    return n_chunks


async def _emit_chunk_sample(session: AsyncSession, n: int = 800) -> None:
    """Write a chunk sample JSONL for the synth_incidents pipeline."""
    q = select(ChunkRow).limit(n)
    rows = (await session.execute(q)).scalars().all()
    CHUNK_SAMPLE_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CHUNK_SAMPLE_OUT.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(
                json.dumps(
                    {
                        "chunk_id": str(r.id),
                        "document_id": str(r.document_id),
                        "page": r.page,
                        "section_path": r.section_path,
                        "text": r.text,
                        "machine_kind": r.machine_kind,
                        "trust": r.trust,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    _log(f"chunk sample -> {CHUNK_SAMPLE_OUT} ({len(rows)} rows)")


_HNSW_INDEXES = (
    "ix_chunks_embedding_hnsw",
    "ix_incidents_embedding_hnsw",
)


async def _drop_hnsw_indexes() -> None:
    """Drop pgvector HNSW indexes for bulk insert speed.

    Maintaining a 1024-dim HNSW on every INSERT slows ingest 10-30x. We rebuild
    once at the end, which is dramatically faster than incremental maintenance.
    """
    async with async_engine.begin() as conn:
        for idx in _HNSW_INDEXES:
            await conn.execute(text(f"DROP INDEX IF EXISTS {idx}"))


async def _rebuild_hnsw_indexes() -> None:
    """Recreate HNSW indexes after bulk ingest."""
    async with async_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_chunks_embedding_hnsw "
                "ON chunks USING hnsw (embedding vector_cosine_ops) "
                "WITH (m = 16, ef_construction = 64)"
            )
        )
        await conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_incidents_embedding_hnsw "
                "ON incidents USING hnsw (embedding vector_cosine_ops) "
                "WITH (m = 16, ef_construction = 64)"
            )
        )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-sample", action="store_true", help="Also emit chunk sample JSONL for synth.")
    parser.add_argument("--skip-index-rebuild", action="store_true",
                        help="Drop HNSW for speed; do not rebuild after.")
    args = parser.parse_args()

    manuals = _scan_manuals()
    if not manuals:
        _log("No manuals found. Run `make fetch-manuals` first.")
        return 1

    _log(f"Ingesting {len(manuals)} manuals...")
    _log("Dropping HNSW indexes for bulk insert speed...")
    await _drop_hnsw_indexes()

    embedder = Embedder()  # cache=None during ingest (we want fresh embeds persisted to DB)
    t0 = time.perf_counter()

    async with AsyncSessionLocal() as session:
        total = 0
        for i, (path, meta) in enumerate(manuals, start=1):
            t_doc = time.perf_counter()
            try:
                n = await _ingest_one(session, embedder, path, meta)
                total += n
                _log(f"  [{i}/{len(manuals)}] +{n} chunks in {time.perf_counter() - t_doc:.1f}s "
                     f"(total={total}, elapsed={time.perf_counter() - t0:.0f}s)")
            except Exception as exc:  # noqa: BLE001
                _log(f"  ERR {path}: {exc}")
                await session.rollback()
        _log(f"Ingest finished. total_chunks={total} in {time.perf_counter() - t0:.0f}s")

        if args.emit_sample:
            await _emit_chunk_sample(session)

    if not args.skip_index_rebuild:
        _log("Rebuilding HNSW indexes (one-time cost)...")
        t_idx = time.perf_counter()
        await _rebuild_hnsw_indexes()
        _log(f"HNSW rebuilt in {time.perf_counter() - t_idx:.0f}s")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
