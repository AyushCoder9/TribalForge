"""Ingest pipeline: raw text -> chunks -> embeddings -> Postgres.

The pipeline is idempotent at document-level via content_hash. Re-running it
on the same source replaces nothing — duplicates are skipped early.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.models import Chunk as ChunkRow
from apps.api.db.models import Document as DocRow
from apps.api.db.repos import ChunkRepo, DocumentRepo
from apps.api.rag.chunker import TextChunk, chunk_text
from apps.api.rag.embedder import Embedder
from apps.api.settings import get_settings


@dataclass
class IngestDoc:
    title: str
    kind: str                # DocumentKind.value
    machine_kind: str        # MachineKind.value
    trust: str               # SourceTrust.value
    text: str
    vendor: str | None = None
    model: str | None = None
    pages: int | None = None
    source_url: str | None = None
    source_id: str | None = None
    is_synthetic: bool = False
    extra: dict | None = None
    page_map: list[tuple[int, str]] | None = None  # optional [(page, text)] for PDFs


def _content_hash(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=16).hexdigest()


class Ingestor:
    def __init__(self, session: AsyncSession, embedder: Embedder) -> None:
        self.session = session
        self.embedder = embedder
        self.documents = DocumentRepo(session)
        self.chunks = ChunkRepo(session)
        self.settings = get_settings()

    async def ingest(self, doc: IngestDoc) -> tuple[DocRow, int]:
        """Returns (document_row, n_chunks). Skips when content_hash already exists."""
        chash = _content_hash(doc.text)
        existing = await self.documents.by_hash(chash)
        if existing is not None:
            return existing, 0

        row = DocRow(
            title=doc.title,
            kind=doc.kind,
            machine_kind=doc.machine_kind,
            vendor=doc.vendor,
            model=doc.model,
            pages=doc.pages,
            source_url=doc.source_url,
            source_id=doc.source_id,
            trust=doc.trust,
            is_synthetic=doc.is_synthetic,
            content_hash=chash,
            extra=doc.extra or {},
        )
        await self.documents.add(row)

        all_chunks: list[TextChunk] = []
        if doc.page_map:
            for page_num, page_text in doc.page_map:
                if not page_text.strip():
                    continue
                all_chunks.extend(chunk_text(page_text, page=page_num))
        else:
            all_chunks.extend(chunk_text(doc.text))

        if not all_chunks:
            await self.session.commit()
            return row, 0

        texts = [c.text for c in all_chunks]
        vecs = await self.embedder.encode(texts)

        rows = [
            ChunkRow(
                document_id=row.id,
                section_path=list(c.section_path),
                page=c.page,
                text=c.text,
                token_count=c.token_count,
                embedding=v,
                machine_kind=doc.machine_kind,
                trust=doc.trust,
                is_synthetic=doc.is_synthetic,
            )
            for c, v in zip(all_chunks, vecs, strict=True)
        ]
        await self.chunks.add_many(rows)
        await self.session.commit()
        return row, len(rows)
