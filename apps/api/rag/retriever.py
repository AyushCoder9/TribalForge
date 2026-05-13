"""Top-level retrieval orchestrator: BM25 + dense -> RRF -> rerank -> top-K."""

from __future__ import annotations

from shared.enums import AgentStepKind, MachineKind, SourceTrust
from shared.schemas import ChunkRef, RetrievalResult
from tracelib import step_span

from apps.api.db.repos import ChunkRepo
from apps.api.rag.embedder import Embedder
from apps.api.rag.hybrid import rrf_fuse
from apps.api.rag.reranker import Reranker
from apps.api.settings import get_settings


class Retriever:
    def __init__(
        self,
        chunk_repo: ChunkRepo,
        embedder: Embedder,
        reranker: Reranker | None,
    ) -> None:
        self.chunks = chunk_repo
        self.embedder = embedder
        self.reranker = reranker
        self.settings = get_settings()

    async def search(
        self,
        query: str,
        machine_kind: MachineKind,
        top_k: int | None = None,
    ) -> RetrievalResult:
        top_k = top_k or self.settings.rerank_top_k

        with step_span(AgentStepKind.RETRIEVE, "bm25") as s:
            bm25 = await self.chunks.bm25_search(
                query=query,
                machine_kind=machine_kind.value,
                top_k=self.settings.retrieve_top_k,
            )
            s.attr(n_bm25=len(bm25))

        with step_span(AgentStepKind.RETRIEVE, "dense") as s:
            qvec = await self.embedder.encode_one(query)
            dense = await self.chunks.dense_search(
                embedding=qvec,
                machine_kind=machine_kind.value,
                top_k=self.settings.retrieve_top_k,
            )
            s.attr(n_dense=len(dense))

        with step_span(AgentStepKind.RETRIEVE, "rrf-fuse") as s:
            fused = rrf_fuse(
                bm25=bm25,
                dense=dense,
                key=lambda c: c.id,
            )
            s.attr(n_fused=len(fused))

        candidates = [f.item for f in fused[: self.settings.retrieve_top_k]]

        # Rerank if enabled.
        if self.reranker is not None and candidates:
            with step_span(AgentStepKind.RERANK, "cross-encoder") as s:
                scores = await self.reranker.score(query, [c.text for c in candidates])
                ranked = sorted(
                    zip(candidates, scores, strict=True),
                    key=lambda x: -x[1],
                )[:top_k]
                s.attr(top1_score=ranked[0][1] if ranked else 0.0, k=len(ranked))
                top = [(c, s2) for c, s2 in ranked]
        else:
            top = [(c, 1.0 - i / max(len(candidates), 1)) for i, c in enumerate(candidates[:top_k])]

        # Resolve titles in one shot
        doc_titles: dict = {}
        for c, _ in top:
            doc_titles.setdefault(c.document_id, None)
        if doc_titles:
            from sqlalchemy import select

            from apps.api.db.models import Document

            res = await self.chunks.s.execute(select(Document).where(Document.id.in_(doc_titles.keys())))
            for d in res.scalars().all():
                doc_titles[d.id] = d.title

        refs = [
            ChunkRef(
                chunk_id=c.id,
                document_id=c.document_id,
                document_title=doc_titles.get(c.document_id) or "(untitled)",
                section_path=c.section_path or [],
                page=c.page,
                text=c.text,
                score=float(s),
                trust=SourceTrust(c.trust),
            )
            for c, s in top
        ]

        return RetrievalResult(
            query=query,
            candidates=refs,
            retrieved_total=len(fused),
            bm25_used=True,
            dense_used=True,
            rerank_used=self.reranker is not None,
        )
