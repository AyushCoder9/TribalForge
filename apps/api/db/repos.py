"""Thin async repositories. Keep query logic here, not in routers."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.models import (
    AgentSpan,
    AgentTrace,
    Chunk,
    Diagnosis,
    Document,
    EvalCaseResult,
    EvalRun,
    FeatureFlag,
    Incident,
    User,
)


class DocumentRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def add(self, doc: Document) -> Document:
        self.s.add(doc)
        await self.s.flush()
        return doc

    async def get(self, doc_id: UUID) -> Document | None:
        return await self.s.get(Document, doc_id)

    async def by_hash(self, content_hash: str) -> Document | None:
        q = select(Document).where(Document.content_hash == content_hash).limit(1)
        return (await self.s.execute(q)).scalar_one_or_none()


class ChunkRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def add_many(self, chunks: Sequence[Chunk]) -> None:
        self.s.add_all(list(chunks))
        await self.s.flush()

    async def get(self, chunk_id: UUID) -> Chunk | None:
        return await self.s.get(Chunk, chunk_id)

    async def dense_search(
        self,
        embedding: list[float],
        machine_kind: str | None,
        top_k: int = 50,
        min_trust: tuple[str, ...] = ("oem", "regulator", "vetted_expert", "forum"),
    ) -> list[tuple[Chunk, float]]:
        """Cosine-distance search on chunks.embedding via pgvector.

        Returns list of (Chunk, similarity) where similarity = 1 - cosine_distance.
        """
        # Built with raw SQL to keep pgvector ops clean and use the HNSW index.
        # asyncpg has no built-in pgvector codec — pass embedding as text and cast
        # to ::vector server-side.
        emb_literal = "[" + ",".join(repr(float(v)) for v in embedding) + "]"
        params: dict[str, object] = {
            "emb": emb_literal,
            "k": top_k,
            "trusts": list(min_trust),
        }
        where_machine = ""
        if machine_kind and machine_kind != "unknown":
            where_machine = "AND machine_kind = :mk"
            params["mk"] = machine_kind

        sql = text(
            f"""
            SELECT id, 1 - (embedding <=> CAST(:emb AS vector)) AS sim
            FROM chunks
            WHERE embedding IS NOT NULL
              AND trust = ANY(:trusts)
              {where_machine}
            ORDER BY embedding <=> CAST(:emb AS vector)
            LIMIT :k
            """
        )
        rows = (await self.s.execute(sql, params)).all()
        if not rows:
            return []
        ids = [r[0] for r in rows]
        sims = {r[0]: float(r[1]) for r in rows}
        chunks = (
            (await self.s.execute(select(Chunk).where(Chunk.id.in_(ids)))).scalars().all()
        )
        # Preserve scored order
        ordered = sorted(chunks, key=lambda c: -sims.get(c.id, 0.0))
        return [(c, sims[c.id]) for c in ordered]

    async def bm25_search(
        self,
        query: str,
        machine_kind: str | None,
        top_k: int = 50,
    ) -> list[tuple[Chunk, float]]:
        """Full-text search via tsv. Returns (Chunk, ts_rank)."""
        params: dict[str, object] = {"q": query, "k": top_k}
        where_machine = ""
        if machine_kind and machine_kind != "unknown":
            where_machine = "AND machine_kind = :mk"
            params["mk"] = machine_kind

        sql = text(
            f"""
            SELECT id, ts_rank_cd(tsv, plainto_tsquery('english', :q)) AS rank
            FROM chunks
            WHERE tsv @@ plainto_tsquery('english', :q)
              {where_machine}
            ORDER BY rank DESC
            LIMIT :k
            """
        )
        rows = (await self.s.execute(sql, params)).all()
        if not rows:
            return []
        ids = [r[0] for r in rows]
        ranks = {r[0]: float(r[1]) for r in rows}
        chunks = (
            (await self.s.execute(select(Chunk).where(Chunk.id.in_(ids)))).scalars().all()
        )
        ordered = sorted(chunks, key=lambda c: -ranks.get(c.id, 0.0))
        return [(c, ranks[c.id]) for c in ordered]


class IncidentRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def add(self, inc: Incident) -> Incident:
        self.s.add(inc)
        await self.s.flush()
        return inc

    async def list_recent(self, machine_kind: str | None, limit: int = 50) -> list[Incident]:
        q = select(Incident).order_by(Incident.created_at.desc()).limit(limit)
        if machine_kind:
            q = q.where(Incident.machine_kind == machine_kind)
        return list((await self.s.execute(q)).scalars().all())


class TraceRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def create_trace(
        self,
        trace_id: UUID,
        machine_kind: str,
        machine_model: str | None,
        query: str,
    ) -> AgentTrace:
        t = AgentTrace(
            id=trace_id,
            machine_kind=machine_kind,
            machine_model=machine_model,
            query=query,
        )
        self.s.add(t)
        await self.s.flush()
        return t

    async def finalize_trace(
        self,
        trace_id: UUID,
        total_duration_ms: int,
        total_tokens: int,
        total_cost_usd: float,
        diagnosis_id: UUID | None,
        status: str = "ok",
    ) -> None:
        t = await self.s.get(AgentTrace, trace_id)
        if t is None:
            return
        t.total_duration_ms = total_duration_ms
        t.total_tokens = total_tokens
        t.total_cost_usd = total_cost_usd
        t.diagnosis_id = diagnosis_id
        t.status = status

    async def add_spans(self, spans: Sequence[AgentSpan]) -> None:
        self.s.add_all(list(spans))
        await self.s.flush()

    async def get_trace(self, trace_id: UUID) -> AgentTrace | None:
        return await self.s.get(AgentTrace, trace_id)

    async def get_spans(self, trace_id: UUID) -> list[AgentSpan]:
        q = select(AgentSpan).where(AgentSpan.trace_id == trace_id).order_by(AgentSpan.started_at)
        return list((await self.s.execute(q)).scalars().all())


class DiagnosisRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def add(self, d: Diagnosis) -> Diagnosis:
        self.s.add(d)
        await self.s.flush()
        return d

    async def get(self, did: UUID) -> Diagnosis | None:
        return await self.s.get(Diagnosis, did)


class EvalRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def create_run(
        self,
        suite: str,
        git_sha: str | None,
        model_reasoner: str,
        model_fast: str,
        started_at: datetime,
    ) -> EvalRun:
        r = EvalRun(
            suite=suite,
            git_sha=git_sha,
            model_reasoner=model_reasoner,
            model_fast=model_fast,
            started_at=started_at,
        )
        self.s.add(r)
        await self.s.flush()
        return r

    async def finalize_run(
        self,
        run_id: UUID,
        finished_at: datetime,
        metrics: dict,
        passed: bool,
    ) -> None:
        r = await self.s.get(EvalRun, run_id)
        if r is None:
            return
        r.finished_at = finished_at
        r.metrics = metrics
        r.passed = passed

    async def add_case_result(self, row: EvalCaseResult) -> EvalCaseResult:
        self.s.add(row)
        await self.s.flush()
        return row

    async def history(self, suite: str, limit: int = 30) -> list[EvalRun]:
        q = (
            select(EvalRun)
            .where(EvalRun.suite == suite)
            .order_by(EvalRun.started_at.desc())
            .limit(limit)
        )
        return list((await self.s.execute(q)).scalars().all())


class FeatureFlagRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def all(self) -> list[FeatureFlag]:
        q = select(FeatureFlag).order_by(FeatureFlag.key)
        return list((await self.s.execute(q)).scalars().all())

    async def get(self, key: str) -> FeatureFlag | None:
        return await self.s.get(FeatureFlag, key)

    async def set_enabled(self, key: str, enabled: bool) -> FeatureFlag | None:
        ff = await self.get(key)
        if ff is None:
            return None
        ff.enabled = enabled
        return ff


class UserRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def by_email(self, email: str) -> User | None:
        q = select(User).where(User.email == email)
        return (await self.s.execute(q)).scalar_one_or_none()

    async def add(self, u: User) -> User:
        self.s.add(u)
        await self.s.flush()
        return u
